class AIAnalysisResponse {
  final String analysisId;
  final String sessionId;
  final String modelVersion;
  final String status;
  final DateTime? createdAt;
  final SummaryModel summary;
  final ProbabilitiesModel probabilities;
  final DecisionModel? decision;
  final AttentionAlertModel? attentionAlert;

  AIAnalysisResponse({
    required this.analysisId,
    required this.sessionId,
    required this.modelVersion,
    required this.status,
    this.createdAt,
    required this.summary,
    required this.probabilities,
    this.decision,
    this.attentionAlert,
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
      decision: json['decision'] != null ? DecisionModel.fromJson(json['decision']) : null,
      attentionAlert: json['attention_alert'] != null
          ? AttentionAlertModel.fromJson(json['attention_alert'])
          : null,
    );
  }
}

class AttentionAlertModel {
  final String alertId;
  final String title;
  final String message;
  final String severity;
  final String status;

  AttentionAlertModel({
    required this.alertId,
    required this.title,
    required this.message,
    required this.severity,
    required this.status,
  });

  factory AttentionAlertModel.fromJson(Map<String, dynamic> json) {
    return AttentionAlertModel(
      alertId: json['alert_id'] ?? '',
      title: json['title'] ?? 'ECG session requires attention',
      message: json['message'] ?? '',
      severity: json['severity'] ?? 'attention',
      status: json['status'] ?? 'open',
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
  final bool resultValid;
  final String? displayPrimaryLabel;

  SummaryModel({
    required this.predictionLabel,
    required this.riskLevel,
    required this.recommendation,
    required this.reasoningMessage,
    required this.consistencyScore,
    required this.confidenceScore,
    required this.resultValid,
    this.displayPrimaryLabel,
  });

  factory SummaryModel.fromJson(Map<String, dynamic> json) {
    return SummaryModel(
      predictionLabel: json['prediction_label'] ?? 'Unknown',
      riskLevel: json['risk_level'] ?? 'Unknown',
      recommendation: json['recommendation'] ?? '',
      reasoningMessage: json['reasoning_message'] ?? '',
      consistencyScore: (json['consistency_score'] ?? 0.0).toDouble(),
      confidenceScore: (json['confidence_score'] ?? 0.0).toDouble(),
      resultValid: json['result_valid'] ?? (json['prediction_label'] != 'Unknown'),
      displayPrimaryLabel: json['display_primary_label'],
    );
  }
}

class DecisionModel {
  final String contractVersion;
  final String decisionMode;
  final bool resultValid;
  final String? displayPrimaryLabel;
  final bool secondaryProbabilityThresholdsEnabled;
  final bool multiLabelDecisionEnabled;
  final String probabilitiesVisibility;

  DecisionModel({
    required this.contractVersion,
    required this.decisionMode,
    required this.resultValid,
    this.displayPrimaryLabel,
    required this.secondaryProbabilityThresholdsEnabled,
    required this.multiLabelDecisionEnabled,
    required this.probabilitiesVisibility,
  });

  factory DecisionModel.fromJson(Map<String, dynamic> json) {
    return DecisionModel(
      contractVersion: json['contract_version'] ?? '',
      decisionMode: json['decision_mode'] ?? '',
      resultValid: json['result_valid'] ?? false,
      displayPrimaryLabel: json['display_primary_label'],
      secondaryProbabilityThresholdsEnabled:
          json['secondary_probability_thresholds_enabled'] ?? false,
      multiLabelDecisionEnabled: json['multi_label_decision_enabled'] ?? false,
      probabilitiesVisibility: json['probabilities_visibility'] ?? '',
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
