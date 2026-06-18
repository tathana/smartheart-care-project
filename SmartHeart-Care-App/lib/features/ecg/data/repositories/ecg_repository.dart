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

  /// Polls the analysis endpoint until the status is 'completed' or 'failed'
  /// Throws an exception if polling exceeds [maxAttempts]
  Future<AIAnalysisResponse> pollAnalysis(
    String sessionId, {
    int maxAttempts = 15,
    Duration interval = const Duration(seconds: 3),
  }) async {
    int attempts = 0;
    while (attempts < maxAttempts) {
      try {
        final analysis = await getAnalysis(sessionId);
        // Assuming backend returns status in lowercase
        final status = analysis.status.toLowerCase();
        
        if (status == 'completed' || status == 'failed' || status == 'refused') {
          return analysis;
        }
      } on ApiException catch (e) {
        // If it's a 404, it might just mean the processing hasn't saved the analysis row yet.
        // We continue polling. If it's another error, we rethrow immediately.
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
