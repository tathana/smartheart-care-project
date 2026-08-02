import '../models/session_upload_request.dart';
import '../models/upload_response.dart';
import '../models/ai_analysis_response.dart';
import '../services/ecg_api_service.dart';
import '../../../../core/api/api_exception.dart';

class EcgRepository {
  final EcgApiService _apiService;

  EcgRepository(this._apiService);

  Future<UploadResponse> uploadSession(SessionUploadRequest request) async {
    try {
      return await _apiService.uploadSession(request);
    } catch (e) {
      // Here you could add offline caching logic, retry logic, or analytics logging
      rethrow;
    }
  }

  Future<AIAnalysisResponse> getAnalysis(String sessionId) async {
    try {
      return await _apiService.getAnalysis(sessionId);
    } catch (e) {
      rethrow;
    }
  }

  /// Polls the lightweight lifecycle endpoint, then fetches analysis only when ready.
  /// Throws an exception if polling exceeds [maxAttempts]
  Future<AIAnalysisResponse> pollAnalysis(
    String sessionId, {
    int maxAttempts = 15,
    Duration interval = const Duration(seconds: 3),
  }) async {
    int attempts = 0;
    while (attempts < maxAttempts) {
      try {
        final processing = await _apiService.getProcessingStatus(sessionId);
        final status = processing.status.toLowerCase();

        if (processing.stalled) {
          throw ApiException(message: processing.message, statusCode: 408);
        }
        if (status == 'failed') {
          throw ApiException(message: processing.message, statusCode: 500);
        }
        if (status == 'completed' || status == 'refused') {
          return await getAnalysis(sessionId);
        }
      } on ApiException catch (e) {
        // A brief 404 can occur immediately after upload transaction propagation.
        if (e.statusCode != 404) {
          rethrow;
        }
      }
      
      attempts++;
      await Future.delayed(interval);
    }
    
    throw ApiException(
      message: 'Analysis polling timed out after $maxAttempts attempts',
      statusCode: 408,
    );
  }
}
