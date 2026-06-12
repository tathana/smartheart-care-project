import 'package:flutter/foundation.dart';
import '../../../../main.dart'; // To access the global ecgQualityModel instance

class MobileSqiService {
  static final MobileSqiService _instance = MobileSqiService._internal();
  
  factory MobileSqiService() {
    return _instance;
  }
  
  MobileSqiService._internal();

  /// Validates physical constraints of the signal (flatline, clipping, variance, ZCR)
  bool isSignalPhysicallyValid(List<int> samples) {
    try {
      return ecgQualityModel.isSignalPhysicallyValid(samples);
    } catch (e) {
      debugPrint("[MobileSqiService] Error in physical validity check: $e");
      return false;
    }
  }

  /// Runs the machine learning classifier to determine if signal is high quality
  bool isGoodQuality(List<int> samples) {
    try {
      return ecgQualityModel.isGood(samples);
    } catch (e) {
      debugPrint("[MobileSqiService] Error in ML quality check: $e");
      return false;
    }
  }

  /// Calculates a continuous SQI score for a single window:
  /// - 0.20 if physically invalid
  /// - 0.40 if ML model classifies it as bad quality
  /// - 0.95 if it passes all quality checks
  double calculateWindowSqi(List<int> samples) {
    if (!isSignalPhysicallyValid(samples)) {
      return 0.20;
    }
    if (!isGoodQuality(samples)) {
      return 0.40;
    }
    return 0.95;
  }

  /// Computes the ratio of good quality windows across the entire session
  double calculateSessionQualityRatio(List<bool> windowResults) {
    if (windowResults.isEmpty) return 1.0; // Benefit of doubt
    int goodCount = windowResults.where((result) => result).length;
    return goodCount / windowResults.length;
  }
}
