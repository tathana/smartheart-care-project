class ProcessingStatusResponse {
  final String status;
  final String message;
  final bool terminal;
  final bool retryable;
  final bool stalled;

  ProcessingStatusResponse({
    required this.status,
    required this.message,
    required this.terminal,
    required this.retryable,
    required this.stalled,
  });

  factory ProcessingStatusResponse.fromJson(Map<String, dynamic> json) {
    return ProcessingStatusResponse(
      status: json['status'] ?? 'uploaded',
      message: json['message'] ?? '',
      terminal: json['terminal'] ?? false,
      retryable: json['retryable'] ?? false,
      stalled: json['stalled'] ?? false,
    );
  }
}
