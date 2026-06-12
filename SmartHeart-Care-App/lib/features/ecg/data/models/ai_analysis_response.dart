class AIAnalysisResponse {
  final String analysisId;
  final String sessionId;
  final String modelVersion;
  final String status;
  final DateTime? createdAt;
  final SummaryModel summary;
  final ProbabilitiesModel probabilities;

  AIAnalysisResponse({
    required this.analysisId,
    required this.sessionId,
    required this.modelVersion,
    required this.status,
    this.createdAt,
    required this.summary,
    required this.probabilities,
  });

  factory AIAnalysisResponse.fromJson(Map<String, dynamic> json) {
    return AIAnalysisResponse(
      analysisId: json['analysis_id'] ?? '',
      sessionId: json['session_id'] ?? '',
      modelVersion: json['model_version'] ?? '',
      status: json['status'] ?? '',
      createdAt: json['created_at'] != null ? DateTime.tryParse(json['created_at']) : null,
      summary: SummaryModel.fromJson(json['summary'] ?? {}),
      probabilities: ProbabilitiesModel.fromJson(json['probabilities'] ?? {}),
    );
  }
}

class SummaryModel {
  final String predictionLabel;
  final String riskLevel;
  final String recommendation;
  final String reasoningMessage;
  final double consistencyScore;
  final double confidenceScore;

  SummaryModel({
    required this.predictionLabel,
    required this.riskLevel,
    required this.recommendation,
    required this.reasoningMessage,
    required this.consistencyScore,
    required this.confidenceScore,
  });

  factory SummaryModel.fromJson(Map<String, dynamic> json) {
    return SummaryModel(
      predictionLabel: json['prediction_label'] ?? 'Unknown',
      riskLevel: json['risk_level'] ?? 'Unknown',
      recommendation: json['recommendation'] ?? '',
      reasoningMessage: json['reasoning_message'] ?? '',
      consistencyScore: (json['consistency_score'] ?? 0.0).toDouble(),
      confidenceScore: (json['confidence_score'] ?? 0.0).toDouble(),
    );
  }
}

class ProbabilitiesModel {
  final Map<String, double> raw;
  final Map<String, double> calibrated;

  ProbabilitiesModel({required this.raw, required this.calibrated});

  factory ProbabilitiesModel.fromJson(Map<String, dynamic> json) {
    return ProbabilitiesModel(
      raw: Map<String, double>.from(json['raw']?.map((k, v) => MapEntry(k, (v as num).toDouble())) ?? {}),
      calibrated: Map<String, double>.from(json['calibrated']?.map((k, v) => MapEntry(k, (v as num).toDouble())) ?? {}),
    );
  }
}
