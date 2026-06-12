import 'dart:async';
import 'package:flutter/foundation.dart';
import '../models/user_model.dart';
import '../models/session_model.dart';
import '../models/health_note_model.dart';
import '../repositories/session_repository.dart';
import '../repositories/health_note_repository.dart';
import '../services/sync_service.dart';
import '../services/network_service.dart';
import '../services/cloud_api_service.dart';

/// State management for sessions
class SessionProvider extends ChangeNotifier {
  final SessionRepository _sessionRepository;
  final HealthNoteRepository _noteRepo = HealthNoteRepository();
  
  List<SessionModel> _sessions = [];
  bool _isLoading = false;
  String? _error;
  StreamSubscription? _syncSubscription;

  SessionProvider(this._sessionRepository) {
    _initSyncListener();
  }

  void _initSyncListener() {
    _syncSubscription = SyncService.instance.onSessionUpdated.listen((sessionId) async {
       // Find session in list
       final index = _sessions.indexWhere((s) => s.sessionId == sessionId);
       if (index != -1) {
         final userId = _sessions[index].userId;
         // Refresh specific session
         final updatedSession = await _sessionRepository.getSessionById(userId, sessionId);
         if (updatedSession != null) {
           _sessions[index] = updatedSession;
           notifyListeners();
         }
       }
    });
  }

  @override
  void dispose() {
    _syncSubscription?.cancel();
    super.dispose();
  }

  List<SessionModel> get sessions => _sessions;
  bool get isLoading => _isLoading;
  String? get error => _error;

  /// Load sessions for a user
  Future<void> loadSessions(String userId) async {
    _isLoading = true;
    _error = null;
    notifyListeners();

    try {
      // 1. Load local sessions first (responsive UI)
      _sessions = await _sessionRepository.getSessions(userId);
      _isLoading = false;
      notifyListeners();

      // 2. Fetch from cloud if online to update local storage
      if (NetworkService.instance.isOnline) {
        final cloudSessions = await CloudApiService.instance.fetchSessions();
        if (cloudSessions.isNotEmpty) {
          bool updatedAny = false;
          for (var item in cloudSessions) {
            final sessionId = item['session_id'] as String? ?? '';
            if (sessionId.isEmpty) continue;

            final existing = await _sessionRepository.getSessionById(userId, sessionId);
            if (existing == null) {
              // Construct lightweight model for SQLite placeholder
              final startTimeStr = item['start_time'] as String? ?? item['timestamp'] as String? ?? DateTime.now().toIso8601String();
              final startTime = DateTime.tryParse(startTimeStr);
              final endTimeStr = item['end_time'] as String? ?? '';
              final endTime = DateTime.tryParse(endTimeStr);
              final duration = startTime != null && endTime != null
                  ? endTime.difference(startTime).inSeconds
                  : (item['duration_seconds'] as num? ?? 60).toInt();

              final newSession = SessionModel(
                sessionId: sessionId,
                userId: userId,
                timestamp: startTimeStr,
                durationSeconds: duration,
                averageHeartRate: (item['avg_heart_rate'] as num? ?? item['average_heart_rate'] as num? ?? 0).toInt(),
                samplingRate: (item['sampling_rate'] as num? ?? 125).toInt(),
                ecgSamples: const [], // empty for lightweight sync
                signalQuality: item['signal_quality'] as String? ?? 'Good',
                windowResults: const [], // empty for lightweight sync
                syncStatus: SessionSyncStatus.synced, // mark as synced since it came from server
                updatedAt: DateTime.now().toIso8601String(),
                aiLabel: item['ai_label'] as String?,
                aiConfidence: (item['ai_confidence'] as num?)?.toDouble(),
              );

              await _sessionRepository.saveSession(newSession);
              updatedAny = true;
            } else if (existing.durationSeconds < 0 || (existing.aiLabel == null && item['ai_label'] != null)) {
              // Parse cloud times to correct the duration or add AI labels
              final startTimeStr = item['start_time'] as String? ?? item['timestamp'] as String? ?? DateTime.now().toIso8601String();
              final startTime = DateTime.tryParse(startTimeStr);
              final endTimeStr = item['end_time'] as String? ?? '';
              final endTime = DateTime.tryParse(endTimeStr);
              final duration = startTime != null && endTime != null
                  ? endTime.difference(startTime).inSeconds
                  : (item['duration_seconds'] as num? ?? 60).toInt();

              final updatedSession = existing.copyWith(
                durationSeconds: duration >= 0 ? duration : existing.durationSeconds,
                aiLabel: item['ai_label'] as String? ?? existing.aiLabel,
                aiConfidence: (item['ai_confidence'] as num?)?.toDouble() ?? existing.aiConfidence,
              );
              await _sessionRepository.saveSession(updatedSession);
              updatedAny = true;
            }
          }

          if (updatedAny) {
            // Reload from local storage
            _sessions = await _sessionRepository.getSessions(userId);
            notifyListeners();
          }
        }
      }
    } catch (e) {
      debugPrint("SessionProvider: loadSessions error: $e");
      _error = e.toString();
      _isLoading = false;
      notifyListeners();
    }
  }

  /// Save a new session
  Future<bool> saveSession(SessionModel session) async {
    try {
      await _sessionRepository.saveSession(session);
      // Add to local list
      _sessions.insert(0, session);
      notifyListeners();
      
      // [AUTO-SYNC] Trigger sync
      SyncService.instance.notifyDataChanged();
      
      return true;
    } catch (e) {
      _error = e.toString();
      notifyListeners();
      return false;
    }
  }

  /// Update an existing session
  Future<bool> updateSession(SessionModel session) async {
    try {
      await _sessionRepository.updateSession(session);
      // Update in local list
      final index = _sessions.indexWhere(
        (s) => s.sessionId == session.sessionId,
      );
      if (index != -1) {
        _sessions[index] = session;
        notifyListeners();
      }
      
      // [AUTO-SYNC] Trigger sync
      SyncService.instance.notifyDataChanged();
      
      return true;
    } catch (e) {
      _error = e.toString();
      notifyListeners();
      return false;
    }
  }

  /// Get session by ID (with dynamic cloud download for ECG signals if empty)
  Future<SessionModel?> getSessionById(String userId, String sessionId) async {
    try {
      final localSession = await _sessionRepository.getSessionById(userId, sessionId);
      if (localSession == null) return null;

      final bool needsRepair = localSession.windowResults.isNotEmpty && 
                               !localSession.windowResults.contains(true) && 
                               (localSession.signalQuality == 'Excellent' || localSession.signalQuality == 'Good');

      // If local session exists but has empty ecgSamples (or needs data repair), and we are online, download signal from cloud
      if ((localSession.ecgSamples.isEmpty || needsRepair) && NetworkService.instance.isOnline) {
        debugPrint("SessionProvider: Fetching/repairing session ECG data from cloud...");
        final signalData = await CloudApiService.instance.fetchSessionSignal(sessionId);
        if (signalData != null && signalData['signal'] != null) {
          final serverSignal = signalData['signal'] as List<dynamic>;
          
          // The server returns a normalized float list in range [-1, 1].
          // Scale it by multiplying each value by 1000.0 to match the local ECG player's +/- 2000 uV expected range.
          final signalSamples = serverSignal.map((x) {
            final val = (x as num).toDouble();
            return (val * 1000.0).round();
          }).toList();

          // Get window boundaries if available
          List<bool> windowResults = localSession.windowResults;
          if (signalData['window_boundaries'] != null) {
             final windows = signalData['window_boundaries'] as List<dynamic>;
             if (windows.isNotEmpty) {
                // Reconstruct windowResults status based on overall quality
                final overallQuality = localSession.signalQuality;
                final isGood = overallQuality == 'Good' || overallQuality == 'Normal' || overallQuality == 'Excellent';
                windowResults = List<bool>.generate(windows.length, (index) => isGood);
             }
          }

          final updatedSession = localSession.copyWith(
            ecgSamples: signalSamples,
            windowResults: windowResults,
          );

          // Save the full session locally (SQLite + local JSON file)
          await _sessionRepository.saveSession(updatedSession);
          debugPrint("SessionProvider: Successfully cached/repaired ECG signal data for session $sessionId");
          
          // Also update it in the local list so the UI updates
          final index = _sessions.indexWhere((s) => s.sessionId == sessionId);
          if (index != -1) {
            _sessions[index] = updatedSession;
            notifyListeners();
          }

          return updatedSession;
        }
      }

      return localSession;
    } catch (e) {
      debugPrint("SessionProvider: getSessionById error: $e");
      _error = e.toString();
      notifyListeners();
      return null;
    }
  }

  /// Save OR Update a health note
  Future<String> saveHealthNote(String sessionId, String content) async {
    try {
      // Find session first to check if note exists
      final index = _sessions.indexWhere((s) => s.sessionId == sessionId);
      if (index == -1) throw Exception("Session not found locally");
      final s = _sessions[index];

      String noteId;
      
      if (s.healthNoteId != null) {
        // UPDATE existing
        noteId = s.healthNoteId!;
        final existingNote = HealthNote(
          id: noteId,
          sessionId: sessionId,
          content: content,
          createdAt: DateTime.now().toIso8601String(), // We don't have original creation time here easily without fetch, but repo handles update
          updatedAt: DateTime.now().toIso8601String(),
          syncStatus: SyncStatus.pending,
        );
        // We reuse the ID. content and syncStatus are key.
        await _noteRepo.updateNote(existingNote);
        debugPrint("SessionProvider: Updated existing note $noteId");
      } else {
        // CREATE new
        noteId = DateTime.now().millisecondsSinceEpoch.toString();
        final note = HealthNote(
          id: noteId,
          sessionId: sessionId,
          content: content,
          createdAt: DateTime.now().toIso8601String(),
          updatedAt: DateTime.now().toIso8601String(),
          syncStatus: SyncStatus.pending,
        );
        await _noteRepo.saveNote(note);
        debugPrint("SessionProvider: Created new note $noteId");
      }
      
      // 2. Update local session state
      _sessions[index] = SessionModel(
        sessionId: s.sessionId,
        userId: s.userId,
        timestamp: s.timestamp,
        durationSeconds: s.durationSeconds,
        averageHeartRate: s.averageHeartRate,
        samplingRate: s.samplingRate,
        ecgSamples: s.ecgSamples,
        signalQuality: s.signalQuality,
        exported: s.exported,
        windowResults: s.windowResults,
        hrHistory: s.hrHistory,
        hrvHrAvg: s.hrvHrAvg,
        hrvRmssd: s.hrvRmssd,
        hrvSdnn: s.hrvSdnn,
        hrvMeanRr: s.hrvMeanRr,
        hrvCvRr: s.hrvCvRr,
        healthNote: content,
        healthNoteId: noteId,
        // [NEW] Set pending status immediately
        healthNoteSyncStatus: SessionSyncStatus.pending,
        healthNoteSyncError: null,
        
        previewData: s.previewData,
        totalSamples: s.totalSamples,
        syncStatus: s.syncStatus,
        syncError: s.syncError,
        lastSyncAt: s.lastSyncAt,
        updatedAt: DateTime.now().toIso8601String(),
      );
      notifyListeners();
      
      // [AUTO-SYNC] Trigger sync
      SyncService.instance.notifyDataChanged();

      return noteId;
      
    } catch (e) {
      _error = e.toString();
      notifyListeners();
      rethrow;
    }
  }
  
  /// Delete a health note
  Future<void> deleteHealthNote(String sessionId, String noteId) async {
    try {
      await _noteRepo.deleteNote(noteId);
      
      // Update local session state
      final index = _sessions.indexWhere((s) => s.sessionId == sessionId);
      if (index != -1) {
        final s = _sessions[index];
        _sessions[index] = SessionModel(
          sessionId: s.sessionId,
          userId: s.userId,
          timestamp: s.timestamp,
          durationSeconds: s.durationSeconds,
          averageHeartRate: s.averageHeartRate,
          samplingRate: s.samplingRate,
          ecgSamples: s.ecgSamples,
          signalQuality: s.signalQuality,
          exported: s.exported,
          windowResults: s.windowResults,
          hrHistory: s.hrHistory,
          hrvHrAvg: s.hrvHrAvg,
          hrvRmssd: s.hrvRmssd,
          hrvSdnn: s.hrvSdnn,
          hrvMeanRr: s.hrvMeanRr,
          hrvCvRr: s.hrvCvRr,
          healthNote: null,
          healthNoteId: null,
          previewData: s.previewData,
          totalSamples: s.totalSamples,
          syncStatus: s.syncStatus,
          syncError: s.syncError,
          lastSyncAt: s.lastSyncAt,
          updatedAt: DateTime.now().toIso8601String(),
        );
        notifyListeners();
      }
      
      // [AUTO-SYNC] Trigger sync
      SyncService.instance.notifyDataChanged();
      
    } catch (e) {
      _error = e.toString();
      notifyListeners();
      rethrow;
    }
  }

  /// Clear error
  void clearError() {
    _error = null;
    notifyListeners();
  }
}
