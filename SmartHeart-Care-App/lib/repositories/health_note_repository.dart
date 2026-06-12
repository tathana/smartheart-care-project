import 'package:sqflite/sqflite.dart';
import 'package:flutter/foundation.dart';
import '../models/health_note_model.dart';
import '../services/database_helper.dart';

class HealthNoteRepository {
  final DatabaseHelper _dbHelper = DatabaseHelper.instance;

  Future<void> saveNote(HealthNote note) async {
    final db = await _dbHelper.database;
    // Force pending on new note
    final noteToSave = note.copyWith(
      syncStatus: SyncStatus.pending,
      updatedAt: DateTime.now().toIso8601String(),
    );
    
    await db.insert(
      'health_notes',
      noteToSave.toSql(),
      conflictAlgorithm: ConflictAlgorithm.replace,
    );
  }

  Future<void> updateNote(HealthNote note) async {
    final db = await _dbHelper.database;
    // [CRITICAL FIX] Force sync_status='pending' and updated_at=now
    final noteToUpdate = note.copyWith(
      syncStatus: SyncStatus.pending, 
      updatedAt: DateTime.now().toIso8601String(),
    );

    await db.update(
      'health_notes',
      noteToUpdate.toSql(),
      where: 'id = ?',
      whereArgs: [note.id],
    );
  }

  // [NEW] For SyncService ONLY (avoid forcing pending)
  Future<void> updateNoteSyncStatus(HealthNote note) async {
    final db = await _dbHelper.database;
    debugPrint("LOCAL NOTE MARK SYNCED id=${note.id} status=${note.syncStatus.name}");
    await db.update(
      'health_notes',
      {
        'sync_status': note.syncStatus.name,
        'sync_error': note.syncError,
        'last_sync_at': note.lastSyncAt,
        'firebase_uid': note.firebaseUid,
      },
      where: 'id = ?',
      whereArgs: [note.id],
    );
  }

  Future<void> deleteNote(String noteId) async {
    final db = await _dbHelper.database;
    // Soft delete
    await db.update(
      'health_notes',
      {'is_deleted': 1, 'sync_status': 'pending', 'updated_at': DateTime.now().toIso8601String()},
      where: 'id = ?',
      whereArgs: [noteId],
    );
    debugPrint("DELETE NOTE LOCAL: id=$noteId -> pending");
  }

  Future<List<HealthNote>> getNotesBySessionId(String sessionId) async {
    final db = await _dbHelper.database;
    final maps = await db.query(
      'health_notes',
      where: 'session_id = ? AND is_deleted = 0', // Hide deleted notes from UI
      orderBy: 'created_at DESC',
    );
    return maps.map((e) => HealthNote.fromSql(e)).toList();
  }

  // For SyncService
  Future<List<HealthNote>> getPendingNotes() async {
    final db = await _dbHelper.database;
    final maps = await db.query(
      'health_notes',
      where: "sync_status IN ('pending', 'error')",
    );
    return maps.map((e) => HealthNote.fromSql(e)).toList();
  }
}
