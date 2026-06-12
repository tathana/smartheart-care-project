import 'dart:convert';
import 'dart:math';
import '../utils/signal_processing.dart';

enum SessionSyncStatus { pending, syncing, synced, error }

class SessionModel {
  final String sessionId;
  final String userId;
  final String timestamp; // ISO8601
  final int durationSeconds;
  final int averageHeartRate;
  final int samplingRate;
  final String signalQuality; // 'Good' or 'Bad'
  final bool exported;
  
  // Raw Data (High Volume) - Kept in memory for app logic, but managed carefully
  final List<int> ecgSamples; 
  final List<int> hrHistory;
  
  // Analysis Results
  final List<bool> windowResults;
  
  // HRV Metrics
  final double? hrvHrAvg;
  final double? hrvRmssd;
  final double? hrvSdnn;
  final double? hrvMeanRr;
  final double? hrvCvRr;

  // New Fields for Offline Architecture
  final String previewData; // JSON string of downsampled data
  final int totalSamples;
  final SessionSyncStatus syncStatus;
  final String? syncError;
  final String? lastSyncAt;
  final String updatedAt; // [FIX] Added field

  // Health Note (Convenience field for UI, populated via JOIN)
  final String? healthNote; 
  final String? healthNoteId; // To support deletion
  
  // [NEW] Health Note Sync Fields
  final SessionSyncStatus healthNoteSyncStatus;
  final String? healthNoteSyncError;

  final String? aiLabel;
  final double? aiConfidence;
  
  SessionModel({
    required this.sessionId,
    required this.userId,
    required this.timestamp,
    required this.durationSeconds,
    required this.averageHeartRate,
    required this.samplingRate,
    required this.ecgSamples,
    required this.signalQuality,
    this.exported = false,
    this.windowResults = const [],
    this.hrHistory = const [],
    this.hrvHrAvg,
    this.hrvRmssd,
    this.hrvSdnn,
    this.hrvMeanRr,
    this.hrvCvRr, // [FIX] Rename from hrvCnRr
    this.healthNote, 
    this.healthNoteId,
    // New fields
    String? previewData,
    int? totalSamples,
    this.syncStatus = SessionSyncStatus.pending,
    this.syncError,
    this.lastSyncAt,
    String? updatedAt,
    // [NEW] Health Note Sync Fields
    this.healthNoteSyncStatus = SessionSyncStatus.pending, // Default
    this.healthNoteSyncError,
    this.aiLabel,
    this.aiConfidence,
  }) : 
    this.totalSamples = totalSamples ?? ecgSamples.length,
    this.previewData = previewData ?? _generatePreview(ecgSamples),
    this.updatedAt = updatedAt ?? DateTime.now().toIso8601String();

  SessionModel copyWith({
    String? sessionId,
    String? userId,
    String? timestamp,
    int? durationSeconds,
    int? averageHeartRate,
    int? samplingRate,
    List<int>? ecgSamples,
    String? signalQuality,
    bool? exported,
    List<bool>? windowResults,
    List<int>? hrHistory,
    double? hrvHrAvg,
    double? hrvRmssd,
    double? hrvSdnn,
    double? hrvMeanRr,
    double? hrvCvRr,
    String? healthNote,
    String? healthNoteId,
    String? previewData,
    int? totalSamples,
    SessionSyncStatus? syncStatus,
    String? syncError,
    String? lastSyncAt,
    String? updatedAt,
    SessionSyncStatus? healthNoteSyncStatus,
    String? healthNoteSyncError,
    String? aiLabel,
    double? aiConfidence,
  }) {
    return SessionModel(
      sessionId: sessionId ?? this.sessionId,
      userId: userId ?? this.userId,
      timestamp: timestamp ?? this.timestamp,
      durationSeconds: durationSeconds ?? this.durationSeconds,
      averageHeartRate: averageHeartRate ?? this.averageHeartRate,
      samplingRate: samplingRate ?? this.samplingRate,
      ecgSamples: ecgSamples ?? this.ecgSamples,
      signalQuality: signalQuality ?? this.signalQuality,
      exported: exported ?? this.exported,
      windowResults: windowResults ?? this.windowResults,
      hrHistory: hrHistory ?? this.hrHistory,
      hrvHrAvg: hrvHrAvg ?? this.hrvHrAvg,
      hrvRmssd: hrvRmssd ?? this.hrvRmssd,
      hrvSdnn: hrvSdnn ?? this.hrvSdnn,
      hrvMeanRr: hrvMeanRr ?? this.hrvMeanRr,
      hrvCvRr: hrvCvRr ?? this.hrvCvRr,
      healthNote: healthNote ?? this.healthNote,
      healthNoteId: healthNoteId ?? this.healthNoteId,
      previewData: previewData ?? this.previewData,
      totalSamples: totalSamples ?? this.totalSamples,
      syncStatus: syncStatus ?? this.syncStatus,
      syncError: syncError ?? this.syncError,
      lastSyncAt: lastSyncAt ?? this.lastSyncAt,
      updatedAt: updatedAt ?? this.updatedAt,
      healthNoteSyncStatus: healthNoteSyncStatus ?? this.healthNoteSyncStatus,
      healthNoteSyncError: healthNoteSyncError ?? this.healthNoteSyncError,
      aiLabel: aiLabel ?? this.aiLabel,
      aiConfidence: aiConfidence ?? this.aiConfidence,
    );
  }

  static String _generatePreview(List<int> samples) {
    if (samples.isEmpty) return "[]";
    // Take first 500 points or downsample? Architecture says "visualization points (e.g. first 500 samples)"
    final count = min(samples.length, 500);
    return jsonEncode(samples.sublist(0, count));
  }

  // For Local JSON File (Legacy/Raw Storage)
  Map<String, dynamic> toJson() {
    return {
      'sessionId': sessionId,
      'userId': userId,
      'timestamp': timestamp,
      'durationSeconds': durationSeconds,
      'averageHeartRate': averageHeartRate,
      'samplingRate': samplingRate,
      'ecgSamples': ecgSamples, // Stored in File
      'exported': exported,
      'signalQuality': signalQuality,
      'windowResults': windowResults,
      'hrHistory': hrHistory,
      'hrvHrAvg': hrvHrAvg,
      'hrvRmssd': hrvRmssd,
      'hrvSdnn': hrvSdnn,
      'hrvMeanRr': hrvMeanRr,
      'hrvCvRr': hrvCvRr,
      // Metadata
      'syncStatus': syncStatus.name,
      'healthNote': healthNote, // Optional in JSON
      'aiLabel': aiLabel,
      'aiConfidence': aiConfidence,
    };
  }

  /// [NEW] For Cloud API (HTTPS/JWT Batch Upload)
  Map<String, dynamic> toCloudJson() {
    final ecgData = ecgSamples;
    List<Map<String, dynamic>> windowsJson = [];
    int windowSize = samplingRate * 10; // 10s per window

    Map<String, double> overallMetrics = {
      'hr_avg': hrvHrAvg ?? 0.0,
      'rr_mean': hrvMeanRr ?? 0.0,
      'rr_std': hrvSdnn ?? 0.0,
      'rmssd': hrvRmssd ?? 0.0,
      'cv_rr': hrvCvRr ?? 0.0,
    };

    bool needRecalc = (hrvHrAvg == null || hrvHrAvg == 0) && ecgSamples.isNotEmpty;
    if (needRecalc) {
      try {
        overallMetrics = SignalProcessing.calculateHRV(ecgSamples, samplingRate);
      } catch (e) {
        // Ignored, fallback to 0.0
      }
    }

    for (int i = 0; i < windowResults.length; i++) {
      int startIdx = i * windowSize;
      int endIdx = startIdx + windowSize;

      if (startIdx >= ecgData.length) break;
      if (endIdx > ecgData.length) endIdx = ecgData.length;

      List<int> windowSamples = ecgData.sublist(startIdx, endIdx);

      Map<String, double> metrics = {};
      try {
        metrics = SignalProcessing.calculateHRV(windowSamples, samplingRate);
      } catch (e) {
        // Ignored
      }

      windowsJson.add({
        "id": i + 1,
        "status": windowResults[i] ? "Good" : "Bad",
        "duration_seconds": 10,
        "hr_avg": metrics['hr_avg'] ?? 0.0,
        "hrv_metrics": metrics,
        "sample_count": windowSamples.length,
        "samples": windowSamples,
      });
    }

    return {
      "session_id": sessionId,
      "user_id": userId, // Required by Custom Backend API (via ER Diagram)
      "device_id": "22222222-2222-2222-2222-222222222222", // Fallback Mock
      "timestamp": timestamp,
      "duration_seconds": durationSeconds,
      "sampling_rate": samplingRate,
      "signal_quality": signalQuality,
      "heart_rate": {"average": averageHeartRate, "unit": "bpm"},
      "healthNote": healthNote,
      "quality_stats": {
        "total_windows": windowResults.length,
        "good_windows": windowResults.where((x) => x).length,
        "pass_rate_percent": windowResults.isNotEmpty
            ? (windowResults.where((x) => x).length / windowResults.length * 100).toStringAsFixed(1)
            : "0",
      },
      "hrv_analysis": {
        "hr_avg": overallMetrics['hr_avg'],
        "rr_mean_s": overallMetrics['rr_mean'],
        "rr_std_sdnn": overallMetrics['rr_std'],
        "rmssd": overallMetrics['rmssd'],
        "cv_rr": overallMetrics['cv_rr'],
      },
      "windows": windowsJson,
      "ecg": {"count": ecgData.length, "samples": ecgData},
    };
  }

  factory SessionModel.fromJson(Map<String, dynamic> json) {
    return SessionModel(
      sessionId: json['sessionId'] as String,
      userId: json['userId'] as String,
      timestamp: json['timestamp'] as String,
      durationSeconds: json['durationSeconds'] as int,
      averageHeartRate: json['averageHeartRate'] as int,
      samplingRate: json['samplingRate'] as int,
      ecgSamples: List<int>.from(json['ecgSamples'] ?? []),
      signalQuality: json['signalQuality'] as String? ?? 'Good',
      exported: json['exported'] as bool? ?? false,
      windowResults: (json['windowResults'] as List<dynamic>?)?.map((e) => e as bool).toList() ?? [],
      hrHistory: (json['hrHistory'] as List?)?.cast<int>() ?? [],
      hrvHrAvg: (json['hrvHrAvg'] as num?)?.toDouble(),
      hrvRmssd: (json['hrvRmssd'] as num?)?.toDouble(),
      hrvSdnn: (json['hrvSdnn'] as num?)?.toDouble(),
      hrvMeanRr: (json['hrvMeanRr'] as num?)?.toDouble(),
      hrvCvRr: (json['hrvCvRr'] as num?)?.toDouble(),
      syncStatus: SessionSyncStatus.values.firstWhere(
        (e) => e.name == (json['syncStatus'] as String?),
        orElse: () => SessionSyncStatus.pending,
      ),
      healthNote: json['healthNote'] as String?,
      aiLabel: json['aiLabel'] as String?,
      aiConfidence: (json['aiConfidence'] as num?)?.toDouble(),
    );
  }

  // SQLite Serialization (Metadata Only)
  Map<String, dynamic> toSql() {
    return {
      'id': sessionId,
      'user_id': userId,
      'timestamp': timestamp,
      'duration_seconds': durationSeconds,
      'average_heart_rate': averageHeartRate,
      'sampling_rate': samplingRate,
      'signal_quality': signalQuality,
      'preview_data': previewData,
      'total_samples': totalSamples,
      'sync_status': syncStatus.name,
      'sync_error': syncError,
      'last_sync_at': lastSyncAt,
      'updated_at': updatedAt,
      'ai_label': aiLabel,
      'ai_confidence': aiConfidence,
    };
  }

  factory SessionModel.fromSql(
    Map<String, dynamic> map, {
    List<int>? rawSamples,
    List<bool>? windowResults,
    double? hrvHrAvg,
    double? hrvRmssd,
    double? hrvSdnn,
    double? hrvMeanRr,
    double? hrvCvRr,
  }) {
    return SessionModel(
      sessionId: map['id'] as String,
      userId: map['user_id'] as String,
      timestamp: map['timestamp'] as String,
      durationSeconds: map['duration_seconds'] as int,
      averageHeartRate: map['average_heart_rate'] as int,
      samplingRate: map['sampling_rate'] as int,
      signalQuality: map['signal_quality'] as String,
      ecgSamples: rawSamples ?? [], // Loaded separately from File
      windowResults: windowResults ?? const [],
      hrvHrAvg: hrvHrAvg,
      hrvRmssd: hrvRmssd,
      hrvSdnn: hrvSdnn,
      hrvMeanRr: hrvMeanRr,
      hrvCvRr: hrvCvRr,
      previewData: map['preview_data'] as String?,
      totalSamples: map['total_samples'] as int?,
      syncStatus: SessionSyncStatus.values.firstWhere(
        (e) => e.name == map['sync_status'],
        orElse: () => SessionSyncStatus.pending,
      ),
      syncError: map['sync_error'] as String?,
      lastSyncAt: map['last_sync_at'] as String?,
      updatedAt: map['updated_at'] as String,
      
      healthNote: map['health_note_content'] as String?, // Populated from JOIN
      healthNoteId: map['health_note_id'] as String?, // Populated from JOIN
      
      // [NEW] Parse Health Note Sync Status (from LEFT JOIN)
      healthNoteSyncStatus: map['health_note_sync_status'] != null
          ? SessionSyncStatus.values.firstWhere(
              (e) => e.name == map['health_note_sync_status'],
              orElse: () => SessionSyncStatus.pending,
            )
          : SessionSyncStatus.pending,
      healthNoteSyncError: map['health_note_sync_error'] as String?,
      aiLabel: map['ai_label'] as String?,
      aiConfidence: (map['ai_confidence'] as num?)?.toDouble(),
    );
  }
}
