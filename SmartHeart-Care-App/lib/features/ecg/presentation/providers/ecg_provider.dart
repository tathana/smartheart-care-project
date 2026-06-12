import 'package:flutter/foundation.dart';
import '../../data/repositories/ecg_repository.dart';
import '../../data/models/session_upload_request.dart';
import '../../data/models/ai_analysis_response.dart';
import '../../../../core/api/api_exception.dart';

enum EcgFlowState {
  idle,
  uploading,
  processing,
  completed,
  failed,
}

class EcgProvider extends ChangeNotifier {
  final EcgRepository _repository;

  EcgFlowState _state = EcgFlowState.idle;
  String? _currentSessionId;
  AIAnalysisResponse? _analysisResult;
  String? _errorMessage;
  
  // Cache the last request to enable the retry() feature seamlessly
  SessionUploadRequest? _lastRequest;

  EcgProvider(this._repository);

  // --- Getters ---
  EcgFlowState get state => _state;
  String? get currentSessionId => _currentSessionId;
  AIAnalysisResponse? get analysisResult => _analysisResult;
  String? get errorMessage => _errorMessage;

  // --- Actions ---

  /// Resets the provider back to initial state (e.g., when user starts a new recording)
  void reset() {
    _state = EcgFlowState.idle;
    _currentSessionId = null;
    _analysisResult = null;
    _errorMessage = null;
    _lastRequest = null;
    notifyListeners();
  }

  /// Main orchestration flow: Upload -> Poll -> Save Result
  Future<void> uploadAndAnalyze(SessionUploadRequest request) async {
    _lastRequest = request;
    _errorMessage = null;
    _analysisResult = null;

    try {
      // 1. Uploading State
      _state = EcgFlowState.uploading;
      notifyListeners();

      final uploadResponse = await _repository.uploadSession(request);
      _currentSessionId = uploadResponse.sessionId;

      // 2. Processing State (Polling AI Result)
      _state = EcgFlowState.processing;
      notifyListeners();

      _analysisResult = await _repository.pollAnalysis(_currentSessionId!);

      // Safety check: if backend explicitly marked as failed
      if (_analysisResult!.status.toLowerCase() == 'failed') {
        throw ApiException(message: 'AI Analysis failed on the server', statusCode: 500);
      }

      // 3. Completed State
      _state = EcgFlowState.completed;
      notifyListeners();

    } on ApiException catch (e) {
      _handleError(e);
    } catch (e) {
      _errorMessage = 'An unexpected error occurred. Please try again.';
      _state = EcgFlowState.failed;
      notifyListeners();
    }
  }

  /// Retry the exact same flow if it failed previously
  Future<void> retry() async {
    if (_lastRequest != null) {
      await uploadAndAnalyze(_lastRequest!);
    } else {
      _errorMessage = 'No previous session found to retry.';
      _state = EcgFlowState.failed;
      notifyListeners();
    }
  }

  // --- Error Handling ---

  /// Maps API Exceptions to clean, human-readable UI Error messages (Fail gracefully)
  void _handleError(ApiException error) {
    _state = EcgFlowState.failed;
    
    switch (error.statusCode) {
      case 400:
        _errorMessage = 'Invalid ECG data detected. Please ensure the recording is clear (No NaN/Empty) and try again.';
        break;
      case 422:
        _errorMessage = 'Incomplete data. Please check your connection and recording device.';
        break;
      case 404:
        _errorMessage = 'Analysis session not found. Please try recording again.';
        break;
      case 408:
        _errorMessage = 'Analysis took too long. The server might be busy, please try again later.';
        break;
      case 500:
        _errorMessage = 'Server error during analysis. Our team has been notified.';
        break;
      default:
        _errorMessage = error.message.isNotEmpty 
            ? error.message 
            : 'Network error. Please check your internet connection.';
    }
    
    notifyListeners();
  }
}
