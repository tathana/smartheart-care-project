enum SyncStatus { pending, syncing, synced, error }

class HealthNote {
  final String id;
  final String sessionId;
  final String content;
  final String createdAt;
  final String updatedAt;
  final bool isDeleted;
  final SyncStatus syncStatus;
  final String? syncError;
  final String? lastSyncAt;
  final String? firebaseUid;

  HealthNote({
    required this.id,
    required this.sessionId,
    required this.content,
    required this.createdAt,
    required this.updatedAt,
    this.isDeleted = false,
    this.syncStatus = SyncStatus.pending,
    this.syncError,
    this.lastSyncAt,
    this.firebaseUid,
  });

  HealthNote copyWith({
    String? id,
    String? sessionId,
    String? content,
    String? createdAt,
    String? updatedAt,
    bool? isDeleted,
    SyncStatus? syncStatus,
    String? syncError,
    String? lastSyncAt,
    String? firebaseUid,
  }) {
    return HealthNote(
      id: id ?? this.id,
      sessionId: sessionId ?? this.sessionId,
      content: content ?? this.content,
      createdAt: createdAt ?? this.createdAt,
      updatedAt: updatedAt ?? this.updatedAt,
      isDeleted: isDeleted ?? this.isDeleted,
      syncStatus: syncStatus ?? this.syncStatus,
      syncError: syncError ?? this.syncError,
      lastSyncAt: lastSyncAt ?? this.lastSyncAt,
      firebaseUid: firebaseUid ?? this.firebaseUid,
    );
  }

  Map<String, dynamic> toSql() {
    return {
      'id': id,
      'session_id': sessionId,
      'content': content,
      'created_at': createdAt,
      'updated_at': updatedAt,
      'is_deleted': isDeleted ? 1 : 0,
      'sync_status': syncStatus.name,
      'sync_error': syncError,
      'last_sync_at': lastSyncAt,
      'firebase_uid': firebaseUid,
    };
  }

  factory HealthNote.fromSql(Map<String, dynamic> map) {
    return HealthNote(
      id: map['id'] as String,
      sessionId: map['session_id'] as String,
      content: map['content'] as String? ?? '',
      createdAt: map['created_at'] as String,
      updatedAt: map['updated_at'] as String,
      isDeleted: (map['is_deleted'] as int) == 1,
      syncStatus: SyncStatus.values.firstWhere(
        (e) => e.name == map['sync_status'],
        orElse: () => SyncStatus.pending,
      ),
      syncError: map['sync_error'] as String?,
      lastSyncAt: map['last_sync_at'] as String?,
      firebaseUid: map['firebase_uid'] as String?,
    );
  }

  // For Firestore Sync
  Map<String, dynamic> toFirestore() {
    return {
      'content': content,
      'updatedAt': updatedAt, // In real app, consider FieldValue.serverTimestamp()
      'isDeleted': isDeleted,
    };
  }
}
