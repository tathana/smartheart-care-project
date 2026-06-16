import 'package:flutter/foundation.dart';
import 'package:crypto/crypto.dart'; // [NEW] Import
import 'dart:convert'; // [NEW] Import
import '../models/user_model.dart';
import '../repositories/user_repository.dart';
import '../services/sync_service.dart';
import '../services/auth_service.dart';

/// State management for authentication
class AuthProvider extends ChangeNotifier {
  final UserRepository _userRepository;
  User? _currentUser;
  bool _isLoading = false;
  String? _error;

  AuthProvider(this._userRepository);

  User? get currentUser => _currentUser;
  bool get isLoading => _isLoading;
  String? get error => _error;
  bool get isAuthenticated => _currentUser != null;

  /// Generate deterministic Firebase UID from phone
  String _generateFirebaseUid(String phone) {
    final bytes = utf8.encode(phone);
    final digest = sha256.convert(bytes);
    return digest.toString();
  }

  /// Register a new user
  Future<bool> register(User user) async {
    _isLoading = true;
    _error = null;
    notifyListeners();

    try {
      // Validate phone format (10 digits)
      if (!_isValidPhone(user.phone)) {
        _error = 'Invalid phone number format. Must be 10 digits.';
        _isLoading = false;
        notifyListeners();
        return false;
      }

      // Validate email format
      if (!_isValidEmail(user.email)) {
        _error = 'Invalid email format.';
        _isLoading = false;
        notifyListeners();
        return false;
      }

      // Check if phone already exists
      final phoneExists = await _userRepository.isPhoneExists(user.phone);
      if (phoneExists) {
        _error = 'This phone number is already registered.';
        _isLoading = false;
        notifyListeners();
        return false;
      }

      // Check if email already exists
      final emailExists = await _userRepository.isEmailExists(user.email);
      if (emailExists) {
        _error = 'This email is already registered.';
        _isLoading = false;
        notifyListeners();
        return false;
      }

      // 1. Cloud Register First
      final cloudSuccess = await AuthService.instance.cloudRegister(
        email: user.email,
        phone: user.phone,
        password: user.passwordHash, // Send the SHA-256 hashed password to the cloud
        fullName: user.name,
        gender: user.gender,
        dateOfBirth: user.age, // Storing DOB string in the age field
      );

      if (!cloudSuccess) {
        _error = 'Cloud registration failed. Please try again.';
        _isLoading = false;
        notifyListeners();
        return false;
      }

      // 2. Login to the cloud to get the token and actual user_id
      final tokenData = await AuthService.instance.cloudLogin(user.phone, user.passwordHash);
      if (tokenData == null) {
        _error = 'Failed to authenticate with cloud after registration.';
        _isLoading = false;
        notifyListeners();
        return false;
      }

      final cloudUserId = tokenData['user_id'] as String;

      // Ensure firebaseUid is set
      String uid = user.firebaseUid ?? _generateFirebaseUid(user.phone);
      final userWithUid = User(
        id: cloudUserId, // Use cloud-generated UUID
        phone: user.phone,
        email: user.email,
        passwordHash: user.passwordHash,
        name: user.name,
        age: user.age,
        gender: user.gender,
        firebaseUid: uid,
        cloudLinkStatus: 'linked', // Mark as linked
        createdAt: user.createdAt,
        updatedAt: user.updatedAt,
      );

      await _userRepository.registerUser(userWithUid);
      _currentUser = userWithUid;
      _isLoading = false;
      notifyListeners();
      
      // Trigger initial sync
      SyncService.instance.triggerSync();
      
      return true;
    } catch (e) {
      _error = e.toString();
      _isLoading = false;
      notifyListeners();
      return false;
    }
  }

  /// Validate phone number (10 digits, Thai format)
  bool _isValidPhone(String phone) {
    final phoneRegex = RegExp(r'^0[0-9]{9}$');
    return phoneRegex.hasMatch(phone);
  }

  /// Validate email format
  bool _isValidEmail(String email) {
    final emailRegex = RegExp(
      r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$',
    );
    return emailRegex.hasMatch(email);
  }

  /// Login user by phone and password
  Future<bool> login(String phone, String password) async {
    _isLoading = true;
    _error = null;
    notifyListeners();

    try {
      final localPasswordHash = User.hashPassword(password);
      
      // 1. Authenticate with Cloud first to get JWT token and verify credentials
      final tokenData = await AuthService.instance.cloudLogin(phone, localPasswordHash);
      
      if (tokenData != null) {
        final cloudUserId = tokenData['user_id'] as String;
        final cloudFullName = tokenData['full_name'] as String;
        
        // 2. Fetch full profile from cloud (age, gender, etc.)
        final profileData = await AuthService.instance.cloudGetProfile();
        final cloudDob = profileData?['date_of_birth']?.toString();
        final cloudAge = (cloudDob != null && cloudDob.isNotEmpty) ? cloudDob : (profileData?['age']?.toString() ?? '0');
        final cloudGender = profileData?['gender']?.toString() ?? 'Unknown';
        final cloudEmail = profileData?['email']?.toString() ?? '';
        
        // 3. Sync to local database
        var localUser = await _userRepository.getUserById(cloudUserId);
        if (localUser == null) {
          localUser = User(
            id: cloudUserId,
            name: cloudFullName.isNotEmpty ? cloudFullName : 'User',
            age: cloudAge,
            gender: cloudGender,
            phone: phone,
            email: cloudEmail,
            passwordHash: localPasswordHash,
            firebaseUid: User.generateFirebaseUid(phone),
            cloudLinkStatus: 'linked',
            createdAt: DateTime.now().toIso8601String(),
            updatedAt: DateTime.now().toIso8601String(),
          );
          await _userRepository.registerUser(localUser);
        } else {
          final updatedUser = User(
            id: localUser.id,
            name: cloudFullName.isNotEmpty ? cloudFullName : localUser.name,
            age: cloudAge,
            gender: cloudGender,
            phone: localUser.phone,
            email: cloudEmail.isNotEmpty ? cloudEmail : localUser.email,
            passwordHash: localPasswordHash,
            firebaseUid: localUser.firebaseUid ?? User.generateFirebaseUid(phone),
            cloudLinkStatus: 'linked',
            createdAt: localUser.createdAt,
            updatedAt: DateTime.now().toIso8601String(),
          );
          await _userRepository.registerUser(updatedUser);
          localUser = updatedUser;
        }
        
        _currentUser = localUser;
        _isLoading = false;
        notifyListeners();
        
        // Trigger sync
        SyncService.instance.triggerSync();
        return true;
      } else {
        // Fallback to local offline login if cloud is unreachable
        final user = await _userRepository.loginUser(phone, password);
        if (user != null) {
          _currentUser = user;
          _isLoading = false;
          notifyListeners();
          
          SyncService.instance.triggerSync();
          return true;
        } else {
          _error = 'Invalid phone number or password';
          _isLoading = false;
          notifyListeners();
          return false;
        }
      }
    } catch (e) {
      _error = e.toString();
      _isLoading = false;
      notifyListeners();
      return false;
    }
  }

  /// Logout current user
  void logout() {
    AuthService.instance.clearToken();
    _currentUser = null;
    _error = null;
    notifyListeners();
  }

  /// Clear error message
  void clearError() {
    _error = null;
    notifyListeners();
  }
}
