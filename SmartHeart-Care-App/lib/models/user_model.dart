import 'dart:convert';
import 'package:crypto/crypto.dart';

class User {
  final String id;
  final String name;
  final String age;
  final String gender;
  final String phone;
  final String email;
  final String passwordHash; // Stored as hash
  final String? firebaseUid;
  final String cloudLinkStatus; // 'linked', 'unlinked'
  final String createdAt;
  final String updatedAt;

  User({
    required this.id,
    required this.name,
    required this.age,
    this.gender = 'Unknown',
    required this.phone,
    required this.email,
    String? password, // [FIX] Added param
    String? passwordHash, // Explicit hash
    this.firebaseUid,
    this.cloudLinkStatus = 'unlinked',
    required this.createdAt,
    required this.updatedAt,
  }) : this.passwordHash = password != null ? hashPassword(password) : (passwordHash ?? ""); // [FIX] Initialize hash

  /// Returns calculated age if age stores a DOB date, otherwise returns age as is
  String get displayAge {
    try {
      final birthDate = DateTime.parse(age);
      final today = DateTime.now();
      int calculatedAge = today.year - birthDate.year;
      if (today.month < birthDate.month || (today.month == birthDate.month && today.day < birthDate.day)) {
        calculatedAge--;
      }
      return calculatedAge.toString();
    } catch (_) {
      return age;
    }
  }

  // Helper to hash password
  static String hashPassword(String password) {
    final bytes = utf8.encode(password);
    final digest = sha256.convert(bytes);
    return digest.toString();
  }

  // Generate deterministic Firebase UID from phone
  static String generateFirebaseUid(String phone) {
    final bytes = utf8.encode(phone);
    final digest = sha256.convert(bytes);
    return digest.toString();
  }

  Map<String, dynamic> toJson() => {
    'id': id,
    'name': name,
    'age': age,
    'gender': gender,
    'phone': phone,
    'email': email,
    'passwordHash': passwordHash,
    'firebaseUid': firebaseUid,
    'cloudLinkStatus': cloudLinkStatus,
    'createdAt': createdAt,
    'updatedAt': updatedAt,
  };

  factory User.fromJson(Map<String, dynamic> json) {
    return User(
      id: json['id'] as String,
      name: json['name'] as String,
      age: json['age'] as String,
      gender: json['gender'] as String? ?? 'Unknown',
      phone: json['phone'] as String,
      email: (json['email'] as String?) ?? "",
      passwordHash: (json['passwordHash'] as String?) ?? (json['password'] as String?) ?? "",
      firebaseUid: json['firebaseUid'] as String?,
      cloudLinkStatus: json['cloudLinkStatus'] as String? ?? 'unlinked',
      createdAt: json['createdAt'] as String? ?? DateTime.now().toIso8601String(),
      updatedAt: json['updatedAt'] as String? ?? DateTime.now().toIso8601String(),
    );
  }

  // SQLite Serialization
  Map<String, dynamic> toSql() {
    return {
      'id': id,
      'name': name,
      'age': age,
      'gender': gender,
      'phone': phone,
      'email': email,
      'password_hash': passwordHash,
      'firebase_uid': firebaseUid,
      'cloud_link_status': cloudLinkStatus,
      'created_at': createdAt,
      'updated_at': updatedAt,
    };
  }

  factory User.fromSql(Map<String, dynamic> map) {
    return User(
      id: map['id'] as String,
      name: map['name'] as String? ?? '',
      age: map['age'] as String? ?? '',
      gender: map['gender'] as String? ?? 'Unknown',
      phone: map['phone'] as String,
      email: map['email'] as String? ?? '',
      passwordHash: map['password_hash'] as String,
      firebaseUid: map['firebase_uid'] as String?,
      cloudLinkStatus: map['cloud_link_status'] as String? ?? 'unlinked',
      createdAt: map['created_at'] as String,
      updatedAt: map['updated_at'] as String,
    );
  }
}
