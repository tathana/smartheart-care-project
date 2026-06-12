import 'dart:async';
import 'dart:math' as math;
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:uuid/uuid.dart';
import '../providers/ecg_provider.dart';
import '../../data/models/session_upload_request.dart';
import '../../../../providers/auth_provider.dart';
import '../../data/services/mobile_sqi_service.dart';
import 'processing_screen.dart';
import '../../../../widgets/ecg_waveform_animated.dart';
import '../../../../services/ecg_service.dart';
import '../../../../services/bluetooth_native_service.dart';
import '../../../../providers/bluetooth_provider.dart';
import '../../../../screens/bluetooth_screen.dart';

class UploadScreen extends StatefulWidget {
  const UploadScreen({super.key});

  @override
  State<UploadScreen> createState() => _UploadScreenState();
}

class _UploadScreenState extends State<UploadScreen> {
  StreamSubscription<int>? _ecgSubscription;
  final List<double> _ecgBuffer = []; // Display buffer (max 1250 samples)
  final List<double> _recordingBuffer = []; // 5-minute session buffer (37500 samples)
  
  bool _isStreaming = false;
  bool _isRecording = false;
  double _rollingSqiScore = 0.0;
  bool _isStartingStream = false;
  bool _isStoppingStream = false;
  
  // 5 Minutes = 300 seconds
  static const int totalRecordingSeconds = 300;
  static const int targetSamplesCount = totalRecordingSeconds * 125; // 37,500 samples
  
  BluetoothProvider? _bluetoothProvider;
  Timer? _uiRefreshTimer;

  @override
  void initState() {
    super.initState();
    debugPrint('[UploadScreen] initState called');
    // Periodically refresh the UI to update the countdown smoothly during recording
    _uiRefreshTimer = Timer.periodic(const Duration(milliseconds: 200), (timer) {
      if (_isRecording && mounted) {
        setState(() {});
      }
    });
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    debugPrint('[UploadScreen] didChangeDependencies called');
    final newProvider = Provider.of<BluetoothProvider>(context);
    if (_bluetoothProvider != newProvider) {
      debugPrint('[UploadScreen] BluetoothProvider reference changed');
      _bluetoothProvider?.removeListener(_onBluetoothStateChanged);
      _bluetoothProvider = newProvider;
      _bluetoothProvider?.addListener(_onBluetoothStateChanged);
      
      WidgetsBinding.instance.addPostFrameCallback((_) {
        _onBluetoothStateChanged();
      });
    }
  }

  void _onBluetoothStateChanged() {
    if (!mounted) return;
    final isConnected = _bluetoothProvider?.isConnected ?? false;
    debugPrint('[UploadScreen] Bluetooth state: isConnected = $isConnected');
    if (isConnected && !_isStreaming && !_isRecording) {
      _startRealEcgStream();
    } else if (!isConnected && _isStreaming) {
      _stopRealEcgStream();
    }
  }

  void _startRealEcgStream() async {
    if (_isStartingStream || _isStreaming) return;
    _isStartingStream = true;

    final bluetooth = context.read<BluetoothProvider>();
    if (!bluetooth.isConnected) {
      _isStartingStream = false;
      return;
    }
    
    ECGService().init();
    _ecgSubscription?.cancel();
    _ecgSubscription = ECGService().ecgStream.listen((data) {
      // 1. Maintain preview buffer (max 10 seconds of data for rolling visual)
      if (_ecgBuffer.length >= 1250) {
        _ecgBuffer.removeAt(0);
      }
      _ecgBuffer.add(data.toDouble());

      // 2. Collect samples sequentially if recording is active
      if (_isRecording) {
        _recordingBuffer.add(data.toDouble());
        
        // Auto stop once we reach exactly 5 minutes (37,500 samples)
        if (_recordingBuffer.length >= targetSamplesCount) {
          debugPrint('[UploadScreen] Target samples reached ($targetSamplesCount). Auto-saving session...');
          _finishRecordingAndAnalyze();
        }
      }

      // 3. Compute rolling SQI every 50 samples using a 4-second sliding window (500 samples)
      if (_ecgBuffer.length >= 250) {
        if (_ecgBuffer.length % 50 == 0) {
          final intData = _ecgBuffer
              .sublist(math.max(0, _ecgBuffer.length - 500))
              .map((e) => e.round())
              .toList();
          final sqi = MobileSqiService().calculateWindowSqi(intData);
          if (mounted && !_isRecording) {
            setState(() {
              _rollingSqiScore = sqi;
            });
          }
        }
      }
    });

    try {
      debugPrint('[UploadScreen] Invoking Native startECG...');
      await BluetoothNativeService().startECG(sampleRate: 125);
      if (mounted) {
        setState(() {
          _isStreaming = true;
        });
      }
    } catch (e) {
      debugPrint('[UploadScreen] Native startECG failed: $e');
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Failed to start sensor: $e'),
            backgroundColor: Colors.redAccent,
          ),
        );
      }
    } finally {
      _isStartingStream = false;
    }
  }

  void _stopRealEcgStream() async {
    if (_isStoppingStream || !_isStreaming) return;
    _isStoppingStream = true;
    try {
      await BluetoothNativeService().stopECG();
      if (mounted) {
        setState(() {
          _isStreaming = false;
        });
      }
    } catch (e) {
      debugPrint('[UploadScreen] Native stopECG failed: $e');
    } finally {
      _isStoppingStream = false;
    }
  }

  void _startRecording() {
    if (mounted) {
      setState(() {
        _isRecording = true;
        _recordingBuffer.clear();
      });
      debugPrint('[UploadScreen] 5-minute recording started');
    }
  }

  void _cancelRecording() {
    if (mounted) {
      setState(() {
        _isRecording = false;
        _recordingBuffer.clear();
      });
      debugPrint('[UploadScreen] Recording cancelled by user');
    }
  }

  void _finishRecordingAndAnalyze() async {
    debugPrint('[UploadScreen] Finalizing session...');
    _uiRefreshTimer?.cancel();
    _ecgSubscription?.cancel();
    await BluetoothNativeService().stopECG();

    if (mounted) {
      setState(() {
        _isRecording = false;
        _isStreaming = false;
      });
    }

    final uploadData = List<double>.from(_recordingBuffer);
    
    // Ensure we have at least 1250 samples (10 seconds) for standard processing
    if (uploadData.length < 1250) {
      while (uploadData.length < 1250) {
        uploadData.add(0.0);
      }
    }

    int actualSeconds = uploadData.length ~/ 125;
    debugPrint('[UploadScreen] Finalized with ${uploadData.length} samples ($actualSeconds seconds)');

    // Calculate session SQI score: average of all 10s windows (1250 samples each)
    int windowSize = 1250;
    int numWindows = uploadData.length ~/ windowSize;
    if (numWindows == 0) numWindows = 1;
    double totalSqi = 0.0;
    for (int i = 0; i < numWindows; i++) {
      int startIdx = i * windowSize;
      int endIdx = startIdx + windowSize;
      if (endIdx > uploadData.length) endIdx = uploadData.length;
      final chunk = uploadData.sublist(startIdx, endIdx);
      
      final intChunk = chunk.map((e) => e.round()).toList();
      while (intChunk.length < 1250) {
        intChunk.add(0);
      }
      totalSqi += MobileSqiService().calculateWindowSqi(intChunk);
    }
    double finalSqiScore = totalSqi / numWindows;
    debugPrint('[UploadScreen] Session complete. Final aggregated SQI: $finalSqiScore');

    final provider = context.read<EcgProvider>();
    final authProvider = context.read<AuthProvider>();
    final currentUserId = authProvider.currentUser?.id ?? '11111111-1111-1111-1111-111111111111';

    final sessionRequest = SessionUploadRequest(
      sessionId: const Uuid().v4(),
      deviceId: '22222222-2222-2222-2222-222222222222', 
      userId: currentUserId,   
      startTime: DateTime.now().subtract(Duration(seconds: actualSeconds)).toUtc().toIso8601String(),
      endTime: DateTime.now().toUtc().toIso8601String(),
      sourceSamplingRate: 125,
      mobileSqiScore: finalSqiScore,
      ecgData: uploadData,
    );

    Navigator.of(context).pushReplacement(
      MaterialPageRoute(builder: (_) => const ProcessingScreen()),
    );

    provider.uploadAndAnalyze(sessionRequest);
  }

  @override
  void dispose() {
    _bluetoothProvider?.removeListener(_onBluetoothStateChanged);
    _ecgSubscription?.cancel();
    _uiRefreshTimer?.cancel();
    if (_isStreaming) {
      BluetoothNativeService().stopECG();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final bluetooth = context.watch<BluetoothProvider>();
    final isConnected = bluetooth.isConnected;

    // Quality Indicators
    Color sqiColor = Colors.grey;
    String sqiLabel = 'Stabilizing Signal...';
    IconData sqiIcon = Icons.hourglass_empty;

    if (_rollingSqiScore >= 0.90) {
      sqiColor = const Color(0xFF10B981); // Emerald-500
      sqiLabel = 'Excellent Signal';
      sqiIcon = Icons.check_circle_outline_rounded;
    } else if (_rollingSqiScore >= 0.60) {
      sqiColor = const Color(0xFFF59E0B); // Amber-500
      sqiLabel = 'Moderate Signal';
      sqiIcon = Icons.info_outline_rounded;
    } else if (_rollingSqiScore > 0.0) {
      sqiColor = const Color(0xFFEF4444); // Red-500
      sqiLabel = 'Poor Signal (Stay Still)';
      sqiIcon = Icons.error_outline_rounded;
    }

    // Progress Calculations
    final int samplesCollected = _recordingBuffer.length;
    final double progressFraction = (samplesCollected / targetSamplesCount).clamp(0.0, 1.0);
    final int elapsedSeconds = samplesCollected ~/ 125;
    final int remainingSeconds = (totalRecordingSeconds - elapsedSeconds).clamp(0, totalRecordingSeconds);

    final String elapsedTimeStr = 
        '${(elapsedSeconds ~/ 60).toString()}:${(elapsedSeconds % 60).toString().padLeft(2, "0")}';
    final String remainingTimeStr = 
        '${(remainingSeconds ~/ 60).toString()}:${(remainingSeconds % 60).toString().padLeft(2, "0")}';

    return PopScope(
      canPop: !_isRecording,
      onPopInvokedWithResult: (didPop, result) async {
        if (didPop) return;
        final shouldExit = await showDialog<bool>(
          context: context,
          builder: (context) => AlertDialog(
            backgroundColor: const Color(0xFF1E293B),
            title: const Text('Cancel Session?', style: TextStyle(color: Colors.white, fontWeight: FontWeight.bold)),
            content: const Text(
              'Your current recording progress will be lost. Are you sure you want to exit?',
              style: TextStyle(color: Colors.white70),
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(context, false),
                child: const Text('No, Continue', style: TextStyle(color: Colors.blueAccent, fontWeight: FontWeight.bold)),
              ),
              TextButton(
                onPressed: () {
                  _cancelRecording();
                  Navigator.pop(context, true);
                },
                child: const Text('Yes, Cancel', style: TextStyle(color: Colors.redAccent, fontWeight: FontWeight.bold)),
              ),
            ],
          ),
        );
        if (shouldExit == true && mounted) {
          Navigator.of(context).pop();
        }
      },
      child: Scaffold(
        backgroundColor: const Color(0xFF0F172A), // Premium Dark Slate
        appBar: AppBar(
          title: const Text(
            'Clinical ECG Acquisition',
            style: TextStyle(fontWeight: FontWeight.w700, letterSpacing: 0.5, color: Colors.white),
          ),
        backgroundColor: const Color(0xFF1E293B),
        elevation: 0,
        centerTitle: true,
      ),
      body: SafeArea(
        child: Column(
          children: [
            // Waveform Container Card
            Expanded(
              child: Padding(
                padding: const EdgeInsets.all(16.0),
                child: Container(
                  decoration: BoxDecoration(
                    color: const Color(0xFF1E293B),
                    borderRadius: BorderRadius.circular(24),
                    boxShadow: [
                      BoxShadow(
                        color: Colors.black.withOpacity(0.3),
                        blurRadius: 20,
                        offset: const Offset(0, 10),
                      ),
                    ],
                  ),
                  child: ClipRRect(
                    borderRadius: BorderRadius.circular(24),
                    child: Stack(
                      children: [
                        if (isConnected)
                          AnimatedECG(
                            isRunning: _isStreaming,
                            dataStream: ECGService().ecgStream,
                          )
                        else
                          const Center(
                            child: Column(
                              mainAxisAlignment: MainAxisAlignment.center,
                              children: [
                                Icon(Icons.bluetooth_disabled_rounded, size: 64, color: Colors.white24),
                                SizedBox(height: 16),
                                Text(
                                  'No Sensor Connected',
                                  style: TextStyle(color: Colors.white38, fontSize: 18, fontWeight: FontWeight.w500),
                                ),
                              ],
                            ),
                          ),
                        
                        // Debug overlay pill
                        if (isConnected)
                          Positioned(
                            top: 12,
                            left: 12,
                            child: Container(
                              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                              decoration: BoxDecoration(
                                color: Colors.black.withOpacity(0.6),
                                borderRadius: BorderRadius.circular(12),
                              ),
                              child: Text(
                                'Debug: streaming=$_isStreaming | buffer=${_ecgBuffer.length} | sqi=${_rollingSqiScore.toStringAsFixed(2)}',
                                style: const TextStyle(fontSize: 10, color: Colors.greenAccent, fontFamily: 'monospace'),
                              ),
                            ),
                          ),
                      ],
                    ),
                  ),
                ),
              ),
            ),

            // Controls & States Section
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 24),
              decoration: const BoxDecoration(
                color: Color(0xFF1E293B),
                borderRadius: BorderRadius.only(
                  topLeft: Radius.circular(32),
                  topRight: Radius.circular(32),
                ),
              ),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  if (isConnected) ...[
                    if (_isRecording) ...[
                      // --- ACTIVE RECORDING STATE ---
                      Column(
                        children: [
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Expanded(
                                child: Row(
                                  children: [
                                    _PulseRedDot(),
                                    const SizedBox(width: 8),
                                    const Expanded(
                                      child: Text(
                                        'ECG RECORDING ACTIVE',
                                        style: TextStyle(
                                          color: Colors.white70,
                                          fontWeight: FontWeight.bold,
                                          fontSize: 12,
                                          letterSpacing: 0.5,
                                        ),
                                        overflow: TextOverflow.ellipsis,
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                              const SizedBox(width: 8),
                              Text(
                                'Remaining: $remainingTimeStr',
                                style: const TextStyle(
                                  color: Colors.white,
                                  fontSize: 13,
                                  fontWeight: FontWeight.bold,
                                  fontFamily: 'monospace',
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 16),
                          
                          // Linear progress bar
                          ClipRRect(
                            borderRadius: BorderRadius.circular(8),
                            child: LinearProgressIndicator(
                              value: progressFraction,
                              minHeight: 12,
                              backgroundColor: const Color(0xFF334155),
                              valueColor: const AlwaysStoppedAnimation<Color>(Color(0xFFEF4444)),
                            ),
                          ),
                          const SizedBox(height: 12),
                          
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Text(
                                '$elapsedTimeStr elapsed',
                                style: const TextStyle(color: Colors.white60, fontSize: 13),
                              ),
                              Text(
                                '${(progressFraction * 100).toStringAsFixed(0)}%',
                                style: const TextStyle(color: Colors.white, fontSize: 13, fontWeight: FontWeight.bold),
                              ),
                            ],
                          ),
                          const SizedBox(height: 24),

                          Row(
                            children: [
                              Expanded(
                                child: OutlinedButton(
                                  onPressed: _cancelRecording,
                                  style: OutlinedButton.styleFrom(
                                    foregroundColor: Colors.white70,
                                    side: const BorderSide(color: Color(0xFF475569)),
                                    padding: const EdgeInsets.symmetric(vertical: 16),
                                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
                                  ),
                                  child: const Text('Cancel Session', style: TextStyle(fontWeight: FontWeight.bold)),
                                ),
                              ),
                              const SizedBox(width: 16),
                              if (elapsedSeconds >= 10)
                                Expanded(
                                  child: ElevatedButton(
                                    onPressed: _finishRecordingAndAnalyze,
                                    style: ElevatedButton.styleFrom(
                                      backgroundColor: const Color(0xFF10B981),
                                      foregroundColor: Colors.white,
                                      padding: const EdgeInsets.symmetric(vertical: 16),
                                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
                                    ),
                                    child: const Text('Stop & Save', style: TextStyle(fontWeight: FontWeight.bold)),
                                  ),
                                ),
                            ],
                          ),
                        ],
                      ),
                    ] else ...[
                      // --- PREVIEW / WAITING STATE ---
                      // Live Quality indicator card
                      Container(
                        padding: const EdgeInsets.all(16),
                        decoration: BoxDecoration(
                          color: const Color(0xFF0F172A),
                          borderRadius: BorderRadius.circular(16),
                          border: Border.all(color: sqiColor.withOpacity(0.3), width: 1.5),
                        ),
                        child: Row(
                          children: [
                            Icon(sqiIcon, color: sqiColor, size: 28),
                            const SizedBox(width: 16),
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(
                                    sqiLabel,
                                    style: TextStyle(color: sqiColor, fontWeight: FontWeight.bold, fontSize: 16),
                                  ),
                                  const SizedBox(height: 4),
                                  Text(
                                    _rollingSqiScore > 0.0
                                        ? 'Quality Index: ${(_rollingSqiScore * 100).toStringAsFixed(0)}%'
                                        : 'Awaiting stable contact...',
                                    style: TextStyle(color: sqiColor.withOpacity(0.8), fontSize: 13),
                                  ),
                                ],
                              ),
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(height: 24),

                      // Start button
                      ElevatedButton.icon(
                        onPressed: _rollingSqiScore >= 0.60 ? _startRecording : null,
                        icon: const Icon(Icons.radio_button_checked),
                        label: const Text('Start 5-Minute Acquisition'),
                        style: ElevatedButton.styleFrom(
                          backgroundColor: const Color(0xFFEF4444),
                          foregroundColor: Colors.white,
                          disabledBackgroundColor: const Color(0xFF334155),
                          disabledForegroundColor: Colors.white24,
                          padding: const EdgeInsets.symmetric(vertical: 18),
                          textStyle: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
                          minimumSize: const Size(double.infinity, 56),
                          elevation: 2,
                        ),
                      ),
                      const SizedBox(height: 12),
                      
                      // Status and helper text
                      if (_rollingSqiScore < 0.60)
                        const Text(
                          'Keep still. Button activates when signal quality is stable.',
                          textAlign: TextAlign.center,
                          style: TextStyle(color: Colors.white38, fontSize: 13),
                        )
                      else
                        const Text(
                          'Signal is stable and clean. Press start to record.',
                          textAlign: TextAlign.center,
                          style: TextStyle(color: Color(0xFF10B981), fontSize: 13, fontWeight: FontWeight.w500),
                        ),
                      
                      // Bypass debug link for testing
                      const SizedBox(height: 8),
                      TextButton(
                        onPressed: _startRecording,
                        style: TextButton.styleFrom(
                          foregroundColor: Colors.white24,
                          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                        ),
                        child: const Text(
                          'Bypass Gating & Record (For Testing)',
                          style: TextStyle(fontSize: 11, decoration: TextDecoration.underline),
                        ),
                      ),
                    ],
                  ] else ...[
                    // --- DISCONNECTED STATE ---
                    ElevatedButton.icon(
                      onPressed: () {
                        Navigator.push(
                          context,
                          MaterialPageRoute(builder: (_) => const BluetoothScreen()),
                        );
                      },
                      icon: const Icon(Icons.bluetooth),
                      label: const Text('Connect ECG Sensor'),
                      style: ElevatedButton.styleFrom(
                        backgroundColor: const Color(0xFF3B82F6), // Blue-500
                        foregroundColor: Colors.white,
                        padding: const EdgeInsets.symmetric(vertical: 18),
                        textStyle: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
                        minimumSize: const Size(double.infinity, 56),
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ],
        ),
      ),
    ),
    );
  }
}

class _PulseRedDot extends StatefulWidget {
  @override
  State<_PulseRedDot> createState() => _PulseRedDotState();
}

class _PulseRedDotState extends State<_PulseRedDot> with SingleTickerProviderStateMixin {
  late AnimationController _controller;
  late Animation<double> _animation;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(seconds: 1),
    )..repeat(reverse: true);
    
    _animation = Tween<double>(begin: 0.3, end: 1.0).animate(
      CurvedAnimation(parent: _controller, curve: Curves.easeInOut),
    );
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return FadeTransition(
      opacity: _animation,
      child: Container(
        width: 10,
        height: 10,
        decoration: const BoxDecoration(
          color: Color(0xFFEF4444),
          shape: BoxShape.circle,
        ),
      ),
    );
  }
}
