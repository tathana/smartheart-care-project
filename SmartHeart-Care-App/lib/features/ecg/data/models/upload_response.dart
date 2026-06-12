class UploadResponse {
  final String status;
  final String message;
  final String sessionId;

  UploadResponse({
    required this.status,
    required this.message,
    required this.sessionId,
  });

  factory UploadResponse.fromJson(Map<String, dynamic> json) {
    return UploadResponse(
      status: json['status'] ?? '',
      message: json['message'] ?? '',
      sessionId: json['session_id'] ?? '',
    );
  }
}
