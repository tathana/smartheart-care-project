import 'package:dio/dio.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../core/api/endpoints.dart';

class AuthService {
  static final AuthService instance = AuthService._init();
  String? _cachedToken;

  AuthService._init();

  Future<void> saveToken(String token) async {
    _cachedToken = token;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('smartheart_jwt_token', token);
  }

  Future<String?> getToken() async {
    if (_cachedToken != null) return _cachedToken;
    final prefs = await SharedPreferences.getInstance();
    _cachedToken = prefs.getString('smartheart_jwt_token');
    return _cachedToken;
  }

  Future<void> clearToken() async {
    _cachedToken = null;
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove('smartheart_jwt_token');
  }

  /// Logs in to the cloud backend and saves the JWT token
  Future<Map<String, dynamic>?> cloudLogin(String phone, String password) async {
    try {
      final dio = Dio(BaseOptions(
        baseUrl: Endpoints.baseUrl,
        connectTimeout: const Duration(seconds: 15),
        receiveTimeout: const Duration(seconds: 15),
      ));
      
      final response = await dio.post('/v1/auth/login', data: {
        'phone': phone,
        'password': password,
      });

      if (response.statusCode == 200) {
        final tokenData = response.data;
        await saveToken(tokenData['access_token']);
        return tokenData;
      }
    } catch (e) {
      print('Cloud login failed: $e');
    }
    return null;
  }

   /// Registers user in the cloud backend
   Future<bool> cloudRegister({
     required String email,
     required String phone,
     required String password,
     required String fullName,
     required String gender,
     required String dateOfBirth,
   }) async {
     try {
       final dio = Dio(BaseOptions(
         baseUrl: Endpoints.baseUrl,
         connectTimeout: const Duration(seconds: 15),
         receiveTimeout: const Duration(seconds: 15),
       ));

       final response = await dio.post('/v1/auth/register', data: {
         'email': email,
         'phone': phone,
         'password': password,
         'full_name': fullName,
         'role_id': 'role_patient',
         'gender': gender,
         'date_of_birth': dateOfBirth,
       });

       return response.statusCode == 201;
     } catch (e) {
       print('Cloud register failed: $e');
       return false;
     }
   }

   /// Fetches user profile from cloud backend
   /// Returns profile data including age, gender, full_name
   Future<Map<String, dynamic>?> cloudGetProfile() async {
     try {
       final token = await getToken();
       if (token == null) {
         print('No token available for profile fetch');
         return null;
       }

       final dio = Dio(BaseOptions(
         baseUrl: Endpoints.baseUrl,
         connectTimeout: const Duration(seconds: 15),
         receiveTimeout: const Duration(seconds: 15),
         headers: {
           'Authorization': 'Bearer $token',
         },
       ));

       final response = await dio.get('/v1/auth/me');

       if (response.statusCode == 200) {
         return response.data as Map<String, dynamic>;
       }
     } catch (e) {
       print('Cloud get profile failed: $e');
     }
     return null;
   }
}
