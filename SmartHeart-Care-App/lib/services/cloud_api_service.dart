import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';
import '../core/api/endpoints.dart';
import 'auth_service.dart';

class CloudApiService {
  static final CloudApiService instance = CloudApiService._init();
  final Dio _dio;

  CloudApiService._init() : _dio = Dio() {
    // 1. Basic Dio configuration
    _dio.options.baseUrl = Endpoints.baseUrl;
    _dio.options.connectTimeout = const Duration(seconds: 15);
    _dio.options.receiveTimeout = const Duration(seconds: 15);
    
    // 2. Add interceptor for basic logging (helps with debugging)
    _dio.interceptors.add(LogInterceptor(
      request: true,
      requestHeader: true,
      requestBody: false, // Set to false to avoid flooding console with massive ECG data
      responseHeader: false,
      responseBody: true,
      error: true,
      logPrint: (obj) => debugPrint("CloudAPI: $obj"),
    ));
  }

  /// Uploads the entire ECG session JSON to the Custom Cloud backend
  Future<void> uploadSession(Map<String, dynamic> sessionJson) async {
    try {
      // 1. Retrieve JWT Token from Auth Service
      final token = await AuthService.instance.getToken();
      if (token == null || token.isEmpty) {
        throw Exception("Authentication Error: JWT Token is missing or invalid");
      }

      // 2. Attach Token to Request Headers
      final options = Options(
        headers: {
          "Authorization": "Bearer $token",
          "Content-Type": "application/json",
        },
      );

      // 3. Execute HTTP POST Request
      // Depending on your Backend API design, this endpoint could be /ecg-sessions or similar.
      final response = await _dio.post(
        "/v1/sessions",
        data: sessionJson,
        options: options,
      );

      // 4. Validate Response
      if (response.statusCode == 200 || response.statusCode == 201) {
        debugPrint("CloudAPI: Successfully uploaded session.");
        return;
      } else {
        throw Exception("Server Error: Status Code ${response.statusCode}");
      }
    } on DioException catch (e) {
      // 5. Handle Dio-specific Errors (Network, Timeout, 4xx, 5xx)
      if (e.type == DioExceptionType.connectionTimeout ||
          e.type == DioExceptionType.receiveTimeout) {
        throw Exception("Network Timeout: Could not connect to the cloud server.");
      } else if (e.response != null) {
        // e.g. 400 Bad Request, 401 Unauthorized, 500 Internal Server Error
        final statusCode = e.response?.statusCode;
        final responseData = e.response?.data;
        throw Exception("API Error ($statusCode): $responseData");
      } else {
        throw Exception("Network Error: ${e.message}");
      }
    } catch (e) {
      // Catch any other unexpected Dart errors
      throw Exception("Unexpected Upload Error: $e");
    }
  }

  /// Fetch all active data sharing permissions for the current user
  Future<List<Map<String, dynamic>>> getPermissions() async {
    try {
      final token = await AuthService.instance.getToken();
      if (token == null || token.isEmpty) return [];

      final response = await _dio.get(
        "/v1/permissions",
        options: Options(headers: {"Authorization": "Bearer $token"}),
      );

      if (response.statusCode == 200) {
        return List<Map<String, dynamic>>.from(response.data);
      }
    } catch (e) {
      debugPrint("Get permissions failed: $e");
    }
    return [];
  }

  /// Grant access permission to a clinical expert or family caregiver
  Future<bool> grantPermission(String emailOrPhone, String permissionType) async {
    try {
      final token = await AuthService.instance.getToken();
      if (token == null || token.isEmpty) return false;

      final isEmail = emailOrPhone.contains('@');
      final payload = {
        if (isEmail) 'email': emailOrPhone else 'phone': emailOrPhone,
        'permission_type': permissionType,
      };

      final response = await _dio.post(
        "/v1/permissions/grant",
        data: payload,
        options: Options(headers: {"Authorization": "Bearer $token"}),
      );

      return response.statusCode == 200 || response.statusCode == 201;
    } catch (e) {
      debugPrint("Grant permission failed: $e");
      return false;
    }
  }

  /// Revoke access permission from a clinical expert or family caregiver
  Future<bool> revokePermission(String emailOrPhone) async {
    try {
      final token = await AuthService.instance.getToken();
      if (token == null || token.isEmpty) return false;

      final isEmail = emailOrPhone.contains('@');
      final payload = {
        if (isEmail) 'email': emailOrPhone else 'phone': emailOrPhone,
      };

      final response = await _dio.post(
        "/v1/permissions/revoke",
        data: payload,
        options: Options(headers: {"Authorization": "Bearer $token"}),
      );

      return response.statusCode == 200;
    } catch (e) {
      debugPrint("Revoke permission failed: $e");
      return false;
    }
  }

  /// Fetch all ECG sessions for the current logged-in user (patient)
  Future<List<Map<String, dynamic>>> fetchSessions() async {
    try {
      final token = await AuthService.instance.getToken();
      if (token == null || token.isEmpty) {
        throw Exception("Authentication Error: JWT Token is missing or invalid");
      }

      final response = await _dio.get(
        "/v1/sessions",
        options: Options(headers: {"Authorization": "Bearer $token"}),
      );

      if (response.statusCode == 200 && response.data != null) {
        final data = response.data;
        if (data is Map && data.containsKey('sessions')) {
          return List<Map<String, dynamic>>.from(data['sessions']);
        }
      }
    } catch (e) {
      debugPrint("CloudAPI: Fetch sessions failed: $e");
    }
    return [];
  }

  /// Fetch full ECG signal data for a specific session
  Future<Map<String, dynamic>?> fetchSessionSignal(String sessionId) async {
    try {
      final token = await AuthService.instance.getToken();
      if (token == null || token.isEmpty) {
        throw Exception("Authentication Error: JWT Token is missing or invalid");
      }

      final response = await _dio.get(
        "/v1/sessions/$sessionId/signal",
        options: Options(headers: {"Authorization": "Bearer $token"}),
      );

      if (response.statusCode == 200 && response.data != null) {
        return Map<String, dynamic>.from(response.data);
      }
    } catch (e) {
      debugPrint("CloudAPI: Fetch session signal failed: $e");
    }
    return null;
  }
}

