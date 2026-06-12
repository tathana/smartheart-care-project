import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../providers/ecg_provider.dart';
import 'result_screen.dart';
import '../../../../models/session_model.dart';
import '../../../../providers/session_provider.dart';
import '../../../../providers/auth_provider.dart';
import '../../../../routes/app_routes.dart';

class ProcessingScreen extends StatefulWidget {
  const ProcessingScreen({super.key});

  @override
  State<ProcessingScreen> createState() => _ProcessingScreenState();
}

class _ProcessingScreenState extends State<ProcessingScreen> {
  EcgProvider? _provider;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    // Safely attach listener once
    if (_provider == null) {
      _provider = Provider.of<EcgProvider>(context, listen: false);
      _provider?.addListener(_onStateChange);
    }
  }

  void _onStateChange() {
    if (!mounted) return;
    
    final state = _provider?.state;
    
    if (state == EcgFlowState.completed) {
      final sessionId = _provider?.currentSessionId;
      final analysis = _provider?.analysisResult;
      if (sessionId != null && analysis != null) {
        final sessionProvider = Provider.of<SessionProvider>(context, listen: false);
        final authProvider = Provider.of<AuthProvider>(context, listen: false);
        final userId = authProvider.currentUser?.id;
        if (userId != null) {
          sessionProvider.getSessionById(userId, sessionId).then((localSession) {
            if (localSession != null) {
              final updatedSession = localSession.copyWith(
                syncStatus: SessionSyncStatus.synced,
                aiLabel: analysis.summary.predictionLabel,
                aiConfidence: analysis.summary.confidenceScore,
              );
              sessionProvider.updateSession(updatedSession);
            }
          }).catchError((e) {
            debugPrint("ProcessingScreen: Failed to update local session: $e");
          });
        }
      }

      Navigator.of(context).pushReplacement(
        MaterialPageRoute(builder: (_) => const ResultScreen()),
      );
    } else if (state == EcgFlowState.failed) {
      final error = _provider?.errorMessage ?? 'Unknown Error';
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(error), 
          backgroundColor: Colors.redAccent,
          duration: const Duration(seconds: 4),
        ),
      );
      // Fallback to monitoring screen on failure
      Navigator.pushReplacementNamed(context, AppRoutes.monitoring);
    }
  }

  @override
  void dispose() {
    _provider?.removeListener(_onStateChange);
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            const CircularProgressIndicator(
              color: Colors.blueAccent,
              strokeWidth: 5,
            ),
            const SizedBox(height: 48),
            Consumer<EcgProvider>(
              builder: (context, provider, child) {
                String statusText = 'Initializing...';
                if (provider.state == EcgFlowState.uploading) {
                  statusText = 'Uploading ECG securely...';
                } else if (provider.state == EcgFlowState.processing) {
                  statusText = 'AI is analyzing your ECG...';
                }
                
                return Text(
                  statusText,
                  style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w600),
                );
              },
            ),
            const SizedBox(height: 16),
            const Text(
              'Please do not close the app.',
              style: TextStyle(color: Colors.grey, fontSize: 14),
            ),
          ],
        ),
      ),
    );
  }
}
