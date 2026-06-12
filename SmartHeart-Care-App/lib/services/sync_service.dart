import 'dart:async';
import 'package:cloud_firestore/cloud_firestore.dart';
import 'package:flutter/foundation.dart';
import 'cloud_api_service.dart';
import '../models/session_model.dart';
import '../models/health_note_model.dart';
import '../repositories/health_note_repository.dart';
import '../repositories/sqlite_session_repository.dart';
import '../repositories/sqlite_user_repository.dart';
import 'network_service.dart';
import '../features/ecg/data/models/session_upload_request.dart';
import '../features/ecg/data/services/mobile_sqi_service.dart';

class SyncService {
  static final SyncService instance = SyncService._init();
  final SqliteSessionRepository _sessionRepo = SqliteSessionRepository();
  final SqliteUserRepository _userRepo = SqliteUserRepository();
  final HealthNoteRepository _noteRepo = HealthNoteRepository();
  final FirebaseFirestore _firestore = FirebaseFirestore.instance;

  // Concurrency Guards
  bool _isGlobalSyncing = false;
  final Set<String> _syncingSessionIds = {};

  // Reactive Update Stream (Session ID)
  final _sessionUpdateController = StreamController<String>.broadcast();
  Stream<String> get onSessionUpdated => _sessionUpdateController.stream;

  SyncService._init();

  /// Initialize listener
  void init() {
    debugPrint("SYNC INIT: started"); // [LOG] Init start
    final isOnline = NetworkService.instance.isOnline;
    // We can't easily get UID here because it might not be loaded yet, but we will log it in trigger.
    debugPrint("SYNC INIT: online=$isOnline"); 

    NetworkService.instance.isOnlineNotifier.addListener(() {
      if (NetworkService.instance.isOnline) {
        debugPrint("SYNC: regained online -> triggerSync()"); // [LOG] Regained
        triggerSync();
      }
    });
    debugPrint("SYNC INIT: subscribed to network"); // [LOG] Subscribed
  }

  void dispose() {
    _sessionUpdateController.close(); 
  }

  /// Main Global Sync Trigger
  Future<void> triggerSync() async {
    // Check Guard
    if (_isGlobalSyncing) {
      debugPrint("SyncService: Global Sync already in progress. Skipping.");
      return;
    }

    // Check Network
    if (!NetworkService.instance.isOnline) {
      debugPrint("SYNC ABORT: offline"); // [LOG] Abort
      return;
    }

    _isGlobalSyncing = true;
    debugPrint("SyncService: Starting Global Sync...");

    try {
      await _syncSessions();
      await _syncHealthNotes();
      debugPrint("SyncService: Global Sync Completed.");
    } catch (e) {
      debugPrint("SYNC ERROR: Global Sync Error: $e"); // [LOG] Error
    } finally {
      _isGlobalSyncing = false; // Release Guard
    }
  }

  /// Sync a specific session by ID (Retry logic)
  Future<void> syncSessionById(String sessionId, String userId) async {
    debugPrint('SYNC: syncSessionById called sessionId=$sessionId'); 

    if (_syncingSessionIds.contains(sessionId)) {
      debugPrint("SyncService: Session $sessionId already syncing. Skipping.");
      return;
    }

    if (!NetworkService.instance.isOnline) {
      debugPrint("SYNC ABORT: offline");
      return;
    }

    _syncingSessionIds.add(sessionId);

    try {
      // 1. Fetch Session
      final session = await _sessionRepo.getSessionById(userId, sessionId);
      if (session == null) {
        debugPrint("SyncService: Session $sessionId not found locally.");
        return;
      }

      // 2. Perform Sync
      await _processSingleSession(session);

    } catch (e) {
      debugPrint("SYNC ERROR: Error syncing session $sessionId: $e"); 
    } finally {
      _syncingSessionIds.remove(sessionId);
    }
  }

  /// Sync a specific note by ID (Retry logic)
  Future<void> syncNoteById(String noteId, String sessionId) async {
     // TODO: Implement single note retry if strictly needed by UI, 
     // but for now triggerSync() covers everything.
     // Adding for completeness as requested.
     debugPrint('SYNC: syncNoteById called noteId=$noteId');
     triggerSync(); // Reuse global sync which filters pending items efficiently
  }

  /// Sync Pending Sessions
  Future<void> _syncSessions() async {
    try {
      final pendingSessions = await _sessionRepo.getPendingSessions();
      debugPrint("SyncService: Found ${pendingSessions.length} pending sessions.");

      for (var sessionLite in pendingSessions) {
        if (_syncingSessionIds.contains(sessionLite.sessionId)) {
          continue; 
        }
        
        _syncingSessionIds.add(sessionLite.sessionId);
        
        try {
           final session = await _sessionRepo.getSessionById(sessionLite.userId, sessionLite.sessionId);
           if (session != null) {
             await _processSingleSession(session);
           }
        } catch (e) {
          debugPrint("SYNC ERROR: Error processing session ${sessionLite.sessionId}: $e");
        } finally {
          _syncingSessionIds.remove(sessionLite.sessionId); 
        }
      }
    } catch (e) {
      debugPrint("SYNC ERROR: Error in _syncSessions: $e");
    }
  }

  /// Core Logic to Sync a Single Session
  Future<void> _processSingleSession(SessionModel session) async {
    try {
      // 1. Mark Syncing 
      await _updateSessionStatus(session, SessionSyncStatus.syncing, null);

      // 2. Validate Data
      if (session.ecgSamples.isEmpty && session.totalSamples > 0) {
         throw Exception("Validation Error: ECG samples missing.");
      }
      if (session.samplingRate <= 0) {
        throw Exception("Validation Error: samplingRate must be > 0");
      }

      debugPrint('SYNC SESSION: id=${session.sessionId} status=syncing via Cloud API'); 

      // Calculate start and end times in UTC ISO8601 format
      final DateTime startDt = DateTime.tryParse(session.timestamp) ?? DateTime.now();
      final DateTime endDt = startDt.add(Duration(seconds: session.durationSeconds));

      // 3. Generate JSON Payload matching backend SessionUploadRequest schema
      final uploadRequest = SessionUploadRequest(
        sessionId: session.sessionId,
        deviceId: '22222222-2222-2222-2222-222222222222',
        userId: session.userId,
        startTime: startDt.toUtc().toIso8601String(),
        endTime: endDt.toUtc().toIso8601String(),
        sourceSamplingRate: session.samplingRate,
        mobileSqiScore: session.windowResults.isNotEmpty
            ? MobileSqiService().calculateSessionQualityRatio(session.windowResults)
            : 1.0,
        ecgData: session.ecgSamples.map((e) => e.toDouble()).toList(),
      );

      // 4. Upload to Cloud API
      await CloudApiService.instance.uploadSession(uploadRequest.toJson());

      // 5. Mark Synced (Only if success)
      await _updateSessionStatus(session, SessionSyncStatus.synced, null);
      debugPrint("SYNC: session synced successfully (id=${session.sessionId})");

    } catch (e) {
      debugPrint("SYNC ERROR: Error syncing session ${session.sessionId}: $e"); 
      await _updateSessionStatus(session, SessionSyncStatus.error, e.toString());
      rethrow; 
    }
  }

  /// Helper to update session status in DB
  Future<void> _updateSessionStatus(SessionModel session, SessionSyncStatus status, String? error) async {
     final lastSyncAt = status == SessionSyncStatus.synced ? DateTime.now().toIso8601String() : session.lastSyncAt;
     
     // [Task C] Use safe update method to avoid overwriting unrelated fields
     await _sessionRepo.updateSessionSyncStatus(
       session.sessionId,
       status.name, // Enum to String
       error,
       lastSyncAt,
     );
     
     // Trigger reactive update
     _sessionUpdateController.add(session.sessionId); 
  }

  // Debounce Timer
  Timer? _debounceTimer;

  /// Notify that local data changed, trigger sync after debounce
  void notifyDataChanged() {
    if (_debounceTimer?.isActive ?? false) _debounceTimer!.cancel();
    _debounceTimer = Timer(const Duration(seconds: 2), () {
      debugPrint("SYNC: Data changed (debounced). Triggering auto-sync...");
      triggerSync(); // Checks online internally
    });
  }

  /// Sync Pending Health Notes
  Future<void> _syncHealthNotes() async {
    try {
      final pendingNotes = await _noteRepo.getPendingNotes();
      debugPrint("SyncService: Found ${pendingNotes.length} pending notes.");

      for (var note in pendingNotes) {
        try {
          String? uid = note.firebaseUid;
          if (uid == null) {
            final sessionModel = await _sessionRepo.getSessionById("", note.sessionId);
            if (sessionModel != null) {
               final user = await _userRepo.getUserById(sessionModel.userId);
               uid = user?.firebaseUid;
            }
          }

          if (uid == null) {
             debugPrint("SYNC ABORT: uid null for note ${note.id}"); // [LOG] Abort
             continue; 
          }

          final notePath = 'users/$uid/sessions/${note.sessionId}/health_notes/${note.id}';
          debugPrint("SYNC NOTE: id=${note.id} session=${note.sessionId} content='${note.content}' deleted=${note.isDeleted} uid=$uid path=$notePath"); // [LOG] Note Sync

          final noteRef = _firestore
              .collection('users')
              .doc(uid)
              .collection('sessions')
              .doc(note.sessionId)
              .collection('health_notes')
              .doc(note.id);
          
          final syncData = <String, dynamic>{
            'updatedAt': FieldValue.serverTimestamp(),
            // regarding createdAt: we send local creation time. 
            // merge:true ensures we don't wipe existing fields, 
            // but sending it again ensures it's there if missing.
            'createdAt': note.createdAt, 
          };

          if (note.isDeleted) {
            syncData['isDeleted'] = true;
          } else {
            syncData['content'] = note.content;
            syncData['isDeleted'] = false;
          }

          await noteRef.set(syncData, SetOptions(merge: true));
          
          // Mark Synced
          await _noteRepo.updateNoteSyncStatus(note.copyWith(
            syncStatus: SyncStatus.synced,
            syncError: null,
            lastSyncAt: DateTime.now().toIso8601String(),
            firebaseUid: uid,
          ));
          
          debugPrint("SYNC NOTE SUCCESS id=${note.id}");
          // [NEW] Notify UI to refresh session (and note status)
          debugPrint("UI REFRESH sessionId=${note.sessionId}");
          _sessionUpdateController.add(note.sessionId);

        } catch (e) {
          debugPrint("SYNC ERROR: Error syncing note ${note.id}: $e");
           // Mark Error
           await _noteRepo.updateNoteSyncStatus(note.copyWith(
            syncStatus: SyncStatus.error,
            syncError: e.toString(),
            firebaseUid: note.firebaseUid,
          ));
          // [NEW] Notify UI to refresh session
          _sessionUpdateController.add(note.sessionId);
        }
      }
    } catch (e) {
      debugPrint("SYNC ERROR: Error in _syncHealthNotes: $e");
    }
  }
}
