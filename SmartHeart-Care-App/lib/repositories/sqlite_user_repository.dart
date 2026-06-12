import 'package:sqflite/sqflite.dart';
import '../models/user_model.dart';
import '../services/database_helper.dart';
import 'user_repository.dart';

class SqliteUserRepository implements UserRepository {
  final DatabaseHelper _dbHelper = DatabaseHelper.instance;

  @override
  Future<void> registerUser(User user) async {
    final db = await _dbHelper.database;
    await db.insert(
      'users',
      user.toSql(),
      conflictAlgorithm: ConflictAlgorithm.replace,
    );
  }

  @override
  Future<User?> loginUser(String phone, String password) async {
    final db = await _dbHelper.database;
    // Hash password to compare
    final inputHash = User.hashPassword(password);
    
    final maps = await db.query(
      'users',
      where: 'phone = ? AND password_hash = ?',
      whereArgs: [phone, inputHash],
    );

    if (maps.isNotEmpty) {
      return User.fromSql(maps.first);
    }
    return null;
  }

  @override
  Future<User?> getUserByPhone(String phone) async {
    final db = await _dbHelper.database;
    final maps = await db.query(
      'users',
      where: 'phone = ?',
      whereArgs: [phone],
    );

    if (maps.isNotEmpty) {
      return User.fromSql(maps.first);
    }
    return null;
  }

  @override
  Future<User?> getUserById(String id) async {
    final db = await _dbHelper.database;
    final maps = await db.query(
      'users',
      where: 'id = ?',
      whereArgs: [id],
    );

    if (maps.isNotEmpty) {
      return User.fromSql(maps.first);
    }
    return null;
  }

  @override
  Future<bool> isPhoneExists(String phone) async {
    final user = await getUserByPhone(phone);
    return user != null;
  }

  @override
  Future<bool> isEmailExists(String email) async {
    final db = await _dbHelper.database;
    final maps = await db.query(
      'users',
      columns: ['email'],
      where: 'email = ?',
      whereArgs: [email],
    );
    return maps.isNotEmpty;
  }
}
