import 'dart:async';
import 'package:flutter/foundation.dart';
import '../services/ecg_service.dart';
import '../services/bluetooth_native_service.dart';

/// State management for Bluetooth connection
class BluetoothProvider extends ChangeNotifier {
  String? _connectedDevice;
  String? _macAddress;
  int _selectedSampleRate = 125; // Default sample rate
  StreamSubscription<bool>? _connectionSubscription;

  BluetoothProvider() {
    // Listen to native disconnects
    ECGService().init();
    _connectionSubscription = ECGService().connectionStream.listen((connected) {
      if (!connected && _connectedDevice != null) {
        debugPrint('[BluetoothProvider] Native disconnect received. Clearing state.');
        _connectedDevice = null;
        _macAddress = null;
        notifyListeners();
      }
    });
  }

  String? get connectedDevice => _connectedDevice;
  String? get macAddress => _macAddress;
  int get selectedSampleRate => _selectedSampleRate;
  bool get isConnected => _connectedDevice != null;

  /// Connect to a device
  void connect(String deviceName, String macAddress) {
    _connectedDevice = deviceName;
    _macAddress = macAddress;
    notifyListeners();
  }

  /// Disconnect from current device
  void disconnect() {
    if (_macAddress != null) {
      debugPrint('[BluetoothProvider] Initiating native disconnect for $_macAddress');
      BluetoothNativeService().disconnect(_macAddress!);
    }
    _connectedDevice = null;
    _macAddress = null;
    notifyListeners();
  }

  /// Update the sampling rate
  void setSampleRate(int rate) {
    _selectedSampleRate = rate;
    notifyListeners();
  }

  @override
  void dispose() {
    _connectionSubscription?.cancel();
    super.dispose();
  }
}
