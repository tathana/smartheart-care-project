class SessionUploadRequest {
  final String sessionId;
  final String deviceId;
  final String userId;
  final String startTime;
  final String endTime;
  final int sourceSamplingRate;
  final double mobileSqiScore;
  final List<double> ecgData;

  SessionUploadRequest({
    required this.sessionId,
    required this.deviceId,
    required this.userId,
    required this.startTime,
    required this.endTime,
    required this.sourceSamplingRate,
    required this.mobileSqiScore,
    required this.ecgData,
  });

  Map<String, dynamic> toJson() {
    return {
      'session_id': sessionId,
      'device_id': deviceId,
      'user_id': userId,
      'start_time': startTime,
      'end_time': endTime,
      'source_sampling_rate': sourceSamplingRate,
      'mobile_sqi_score': mobileSqiScore,
      'ecg_data': ecgData,
    };
  }
}
