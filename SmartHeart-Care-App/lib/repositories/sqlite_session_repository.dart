import 'dart:convert';
import 'dart:io';
import 'package:path_provider/path_provider.dart';
import 'package:sqflite/sqflite.dart';
import 'package:flutter/foundation.dart';
import '../models/session_model.dart';
import '../services/database_helper.dart';
import 'session_repository.dart';

class SqliteSessionRepository implements SessionRepository {
  final DatabaseHelper _dbHelper = DatabaseHelper.instance;

  // Helper to get local file for raw data
  Future<File> _getSessionFile(String userId, String sessionId) async {
    final appDir = await getApplicationDocumentsDirectory();
    final sessionDir = Directory('${appDir.path}/sessions/$userId');
    if (!await sessionDir.exists()) {
      await sessionDir.create(recursive: true);
    }
    return File('${sessionDir.path}/$sessionId.json');
  }

  @override
  Future<void> saveSession(SessionModel session) async {
    final db = await _dbHelper.database;
    
    // 1. Save Metadata to SQLite
    await db.insert(
      'sessions',
      session.toSql(),
      conflictAlgorithm: ConflictAlgorithm.replace,
    );

    // 2. Save Full Data (Raw) to File System
    try {
      final file = await _getSessionFile(session.userId, session.sessionId);
      final jsonStr = jsonEncode(session.toJson());
      await file.writeAsString(jsonStr);
    } catch (e) {
      debugPrint("SqliteSessionRepository: Error saving raw file: $e");
      // Decide: Should we throw? If file fails, we might lose raw data.
      // For now, allow metadata to exist even if file fails (sync error will catch it later if validation checks file)
      throw Exception("Failed to save raw session file: $e");
    }
  }

  @override
  Future<void> updateSession(SessionModel session) async {
    final db = await _dbHelper.database;
    
    // Update SQLite (Sync status, errors, etc.)
    await db.update(
      'sessions',
      session.toSql(),
      where: 'id = ?',
      whereArgs: [session.sessionId],
    );
    
    // NOTE: We do NOT update the raw file for metadata changes (sync status) to avoid IO overhead.
    // The raw file is immutable content. 'session.toJson()' includes syncStatus, 
    // so if we wanted to keep them strictly in sync we would write the file.
    // However, the architecture says "Session metadata is IMMUTABLE (no update)... allow updating ONLY sync fields in SQLite".
    // So we touch SQLite ONLY.
  }

  @override
  Future<List<SessionModel>> getSessions(String userId) async {
    final db = await _dbHelper.database;
    // LEFT JOIN to get health note content
    final maps = await db.rawQuery('''
      SELECT s.*, h.content as health_note_content, h.id as health_note_id,
             h.sync_status as health_note_sync_status, h.sync_error as health_note_sync_error
      FROM sessions s
      LEFT JOIN health_notes h ON s.id = h.session_id AND h.is_deleted = 0
      WHERE s.user_id = ?
      GROUP BY s.id
      ORDER BY s.timestamp DESC
    ''', [userId]);

    // Return lightweight models (empty raw samples)
    return maps.map((e) => SessionModel.fromSql(e)).toList();
  }

  @override
  Future<SessionModel?> getSessionById(String userId, String sessionId) async {
    final db = await _dbHelper.database;
    
    // 1. Get Metadata with Note
    final maps = await db.rawQuery('''
      SELECT s.*, h.content as health_note_content, h.id as health_note_id,
             h.sync_status as health_note_sync_status, h.sync_error as health_note_sync_error
      FROM sessions s
      LEFT JOIN health_notes h ON s.id = h.session_id AND h.is_deleted = 0
      WHERE s.id = ?
      GROUP BY s.id
    ''', [sessionId]);

    if (maps.isEmpty) return null;
    final metadataMap = maps.first;

    // 2. Load Raw Data and Analysis from File
    List<int> rawSamples = [];
    List<bool>? windowResults;
    double? hrvHrAvg;
    double? hrvRmssd;
    double? hrvSdnn;
    double? hrvMeanRr;
    double? hrvCvRr;

    try {
      final file = await _getSessionFile(userId, sessionId);
      if (await file.exists()) {
        final content = await file.readAsString();
        final json = jsonDecode(content);
        
        // We trust the file for the raw array and analysis results
        if (json['ecgSamples'] != null) {
          rawSamples = List<int>.from(json['ecgSamples']);
        }
        
        if (json['windowResults'] != null) {
          try {
            windowResults = (json['windowResults'] as List<dynamic>).map((e) => e as bool).toList();
          } catch (e) {
            debugPrint("SqliteSessionRepository: Error parsing windowResults: $e");
          }
        }
        
        // Safely extract HRV values
        hrvHrAvg = (json['hrvHrAvg'] as num?)?.toDouble();
        hrvRmssd = (json['hrvRmssd'] as num?)?.toDouble();
        hrvSdnn = (json['hrvSdnn'] as num?)?.toDouble();
        hrvMeanRr = (json['hrvMeanRr'] as num?)?.toDouble();
        hrvCvRr = (json['hrvCvRr'] as num?)?.toDouble();
      }
    } catch (e) {
      debugPrint("SqliteSessionRepository: Error loading raw file: $e");
    }

    return SessionModel.fromSql(
      metadataMap, 
      rawSamples: rawSamples,
      windowResults: windowResults,
      hrvHrAvg: hrvHrAvg,
      hrvRmssd: hrvRmssd,
      hrvSdnn: hrvSdnn,
      hrvMeanRr: hrvMeanRr,
      hrvCvRr: hrvCvRr,
    );
  }
  
  // Extra method for SyncService to get pending sessions
  Future<List<SessionModel>> getPendingSessions() async {
    final db = await _dbHelper.database;
    final maps = await db.query(
      'sessions',
      where: "sync_status IN ('pending', 'error')",
    );
    return maps.map((e) => SessionModel.fromSql(e)).toList();
  }

  // [Task C] Safe update for sync fields only (prevents data loss)
  Future<void> updateSessionSyncStatus(String sessionId, String status, String? error, String? lastSyncAt) async {
    final db = await _dbHelper.database;
    debugPrint("SYNC DB UPDATE: sessionId=$sessionId updating only sync fields (no ecg overwrite)");
    await db.update(
      'sessions',
      {
        'sync_status': status,
        'sync_error': error,
        'last_sync_at': lastSyncAt,
      },
      where: 'id = ?',
      whereArgs: [sessionId],
    );
  }
}
