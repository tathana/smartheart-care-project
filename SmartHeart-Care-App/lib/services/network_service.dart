import 'dart:async';
import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:flutter/foundation.dart';

/// Service to handle network connectivity status.
///
/// LIMITATION:
/// Currently relies solely on `connectivity_plus`, which checks if the device
/// is connected to a network interface (WiFi/Mobile) but DOES NOT guarantee
/// actual internet access (e.g., in case of captive portals or no upstream connection).
/// To fix this, add `internet_connection_checker` package in the future.
class NetworkService {
  static final NetworkService instance = NetworkService._init();
  
  final Connectivity _connectivity = Connectivity();
  StreamSubscription<List<ConnectivityResult>>? _subscription;

  // Reactive notifier for UI
  final ValueNotifier<bool> isOnlineNotifier = ValueNotifier<bool>(false);

  // Getter for convenience
  bool get isOnline => isOnlineNotifier.value;

  NetworkService._init() {
    _initConnectivity();
    _listenToConnectivityChanges();
  }

  /// Initialize connectivity
  Future<void> _initConnectivity() async {
    try {
      final results = await _connectivity.checkConnectivity();
      _updateConnectionStatus(results);
    } catch (e) {
      debugPrint("NetworkService: Error checking connectivity: $e");
    }
  }

  /// Listen to connectivity changes
  void _listenToConnectivityChanges() {
    _subscription = _connectivity.onConnectivityChanged.listen((results) {
      _updateConnectionStatus(results);
    });
  }

  void _updateConnectionStatus(List<ConnectivityResult> results) {
    // If any of the results is mobile or wifi (or ethernet/vpn), we assume online for now.
    // Note: connectivity_plus 6.0+ returns a List<ConnectivityResult>.
    final isConnected = results.any((result) => 
      result == ConnectivityResult.mobile || 
      result == ConnectivityResult.wifi ||
      result == ConnectivityResult.ethernet || 
      result == ConnectivityResult.vpn
    );

    if (isOnlineNotifier.value != isConnected) {
      isOnlineNotifier.value = isConnected;
      debugPrint("NetworkService: Connection status changed to ${isConnected ? 'ONLINE' : 'OFFLINE'}");
    }
  }

  void dispose() {
    _subscription?.cancel();
    isOnlineNotifier.dispose();
  }
}
