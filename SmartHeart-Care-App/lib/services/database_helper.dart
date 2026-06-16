import 'package:path/path.dart';
import 'package:sqflite/sqflite.dart';
import 'package:flutter/foundation.dart';

class DatabaseHelper {
  static final DatabaseHelper instance = DatabaseHelper._init();
  static Database? _database;

  DatabaseHelper._init();

  Future<Database> get database async {
    if (_database != null) return _database!;
    _database = await _initDB('smartheart_offline.db');
    return _database!;
  }

  Future<Database> _initDB(String filePath) async {
    final dbPath = await getDatabasesPath();
    final path = join(dbPath, filePath);

    return await openDatabase(
      path,
      version: 3,
      onCreate: _createDB,
      onUpgrade: (db, oldVersion, newVersion) async {
        if (oldVersion < 2) {
          try {
            await db.execute('ALTER TABLE sessions ADD COLUMN ai_label TEXT');
            await db.execute('ALTER TABLE sessions ADD COLUMN ai_confidence REAL');
            debugPrint("DatabaseHelper: Upgraded database to version 2 (added ai_label, ai_confidence)");
          } catch (e) {
            debugPrint("DatabaseHelper: Upgrade error: $e");
          }
        }
        if (oldVersion < 3) {
          try {
            await db.execute("ALTER TABLE users ADD COLUMN gender TEXT DEFAULT 'Unknown'");
            debugPrint("DatabaseHelper: Upgraded database to version 3 (added gender)");
          } catch (e) {
            debugPrint("DatabaseHelper: Upgrade error: $e");
          }
        }
      },
    );
  }

  Future<void> _createDB(Database db, int version) async {
    debugPrint('DatabaseHelper: Creating Tables...');

    // 1. Users Table
    await db.execute('''
      CREATE TABLE users (
        id TEXT PRIMARY KEY,
        phone TEXT UNIQUE NOT NULL,
        name TEXT,
        age TEXT,
        gender TEXT DEFAULT 'Unknown',
        email TEXT,
        password_hash TEXT NOT NULL,
        firebase_uid TEXT,
        cloud_link_status TEXT DEFAULT 'unlinked',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
      )
    ''');

    // 2. Sessions Table (Immutable content, mutable sync status)
    // Note: raw_data is NOT stored here from requirement, only metadata & preview_data
    await db.execute('''
      CREATE TABLE sessions (
        id TEXT PRIMARY KEY,
        user_id TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        duration_seconds INTEGER,
        average_heart_rate INTEGER,
        sampling_rate INTEGER,
        signal_quality TEXT,
        preview_data TEXT, 
        total_samples INTEGER,
        sync_status TEXT DEFAULT 'pending',
        sync_error TEXT,
        last_sync_at TEXT,
        updated_at TEXT NOT NULL,
        ai_label TEXT,
        ai_confidence REAL,
        FOREIGN KEY(user_id) REFERENCES users(id)
      )
    ''');

    // 3. Health Notes Table (Full CRUD)
    await db.execute('''
      CREATE TABLE health_notes (
        id TEXT PRIMARY KEY,
        session_id TEXT NOT NULL,
        content TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        is_deleted INTEGER DEFAULT 0,
        sync_status TEXT DEFAULT 'pending',
        sync_error TEXT,
        last_sync_at TEXT,
        firebase_uid TEXT, 
        FOREIGN KEY(session_id) REFERENCES sessions(id)
      )
    ''');
    
    debugPrint('DatabaseHelper: Tables Created Successfully.');
  }

  Future<void> close() async {
    final db = _database;
    if (db != null) {
      await db.close();
    }
  }
}
