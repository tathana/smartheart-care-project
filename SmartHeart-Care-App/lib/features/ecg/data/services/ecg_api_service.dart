import '../../../../core/api/api_client.dart';
import '../../../../core/api/endpoints.dart';
import '../models/session_upload_request.dart';
import '../models/upload_response.dart';
import '../models/ai_analysis_response.dart';
import '../models/processing_status_response.dart';

class EcgApiService {
  final ApiClient _apiClient;

  EcgApiService(this._apiClient);

  Future<UploadResponse> uploadSession(SessionUploadRequest request) async {
    final response = await _apiClient.post(
      Endpoints.uploadSession,
      data: request.toJson(),
    );
    return UploadResponse.fromJson(response.data);
  }

  Future<AIAnalysisResponse> getAnalysis(String sessionId) async {
    final response = await _apiClient.get(
      Endpoints.getAnalysis(sessionId),
    );
    return AIAnalysisResponse.fromJson(response.data);
  }

  Future<ProcessingStatusResponse> getProcessingStatus(String sessionId) async {
    final response = await _apiClient.get(Endpoints.getProcessingStatus(sessionId));
    return ProcessingStatusResponse.fromJson(response.data);
  }
}
