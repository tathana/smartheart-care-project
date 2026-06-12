import 'package:dio/dio.dart';
import 'endpoints.dart';
import 'api_exception.dart';
import '../../services/auth_service.dart';

class ApiClient {
  late final Dio _dio;

  ApiClient() {
    _dio = Dio(BaseOptions(
      baseUrl: Endpoints.baseUrl,
      connectTimeout: const Duration(seconds: 15),
      receiveTimeout: const Duration(seconds: 30),
      headers: {
        'Content-Type': 'application/json',
      },
    ));

    // Automatically inject JWT token if available
    _dio.interceptors.add(InterceptorsWrapper(
      onRequest: (options, handler) async {
        final token = await AuthService.instance.getToken();
        final tokenSnippet = (token != null && token.isNotEmpty)
            ? token.substring(0, token.length > 10 ? 10 : token.length)
            : 'null/empty';
        print('[ApiClient Interceptor] Token retrieved from storage: $tokenSnippet');
        if (token != null && token.isNotEmpty) {
          options.headers['Authorization'] = 'Bearer $token';
          print('[ApiClient Interceptor] Injected Authorization: Bearer $tokenSnippet...');
        } else {
          print('[ApiClient Interceptor] WARNING: Token is empty or null. Authorization header NOT injected.');
        }
        return handler.next(options);
      },
    ));

    // Optional: Add Interceptors for logging
    _dio.interceptors.add(LogInterceptor(
      requestBody: true,
      responseBody: true,
      logPrint: (obj) => print('[DIO LOG] $obj'),
    ));
  }

  Future<Response> post(String path, {dynamic data}) async {
    try {
      return await _dio.post(path, data: data);
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  Future<Response> get(String path) async {
    try {
      return await _dio.get(path);
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  ApiException _handleError(DioException error) {
    String message = 'An unexpected error occurred';
    int? statusCode = error.response?.statusCode;
    dynamic details = error.response?.data;

    if (error.type == DioExceptionType.connectionTimeout ||
        error.type == DioExceptionType.receiveTimeout) {
      message = 'Connection timed out';
    } else if (error.type == DioExceptionType.badResponse) {
      // Handle known backend errors (400, 422, 404, etc.)
      if (details != null && details is Map && details['detail'] != null) {
         // If our FastAPI returns {'detail': '...'}
         if (details['detail'] is String) {
             message = details['detail'];
         } else {
             message = 'Validation Error';
         }
      } else if (statusCode == 404) {
        message = 'Not Found';
      } else if (statusCode == 500) {
        message = 'Server Error';
      }
    } else if (error.type == DioExceptionType.connectionError) {
      message = 'No internet connection or server is down';
    }

    return ApiException(
      statusCode: statusCode,
      message: message,
      details: details,
    );
  }
}
