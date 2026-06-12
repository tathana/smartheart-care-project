import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../providers/ecg_provider.dart';
import '../../../../routes/app_routes.dart';

class ResultScreen extends StatelessWidget {
  const ResultScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<EcgProvider>();
    final result = provider.analysisResult;

    if (result == null) {
      return const Scaffold(body: Center(child: Text('No results available.')));
    }

    final summary = result.summary;
    final label = summary.predictionLabel;
    final isUnknown = label.toLowerCase() == 'unknown';
    final isNormal = label.toLowerCase() == 'normal';
    
    final Color riskColor = isUnknown 
        ? Colors.blueGrey.shade700 
        : (isNormal ? Colors.green.shade600 : Colors.orange.shade800);

    final IconData riskIcon = isUnknown
        ? Icons.security_rounded
        : (isNormal ? Icons.check_circle_rounded : Icons.warning_rounded);

    final String displayLabel = isUnknown ? 'Analysis Refused' : label;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Clinical Analysis'),
        centerTitle: true,
        automaticallyImplyLeading: false, // Prevent going back to processing screen
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(24.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // --- 1. Top Section: Prediction & Confidence ---
            Container(
              padding: const EdgeInsets.symmetric(vertical: 32),
              decoration: BoxDecoration(
                color: riskColor.withOpacity(0.1),
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: riskColor.withOpacity(0.3)),
              ),
              child: Column(
                children: [
                  Icon(
                    riskIcon,
                    size: 72,
                    color: riskColor,
                  ),
                  const SizedBox(height: 16),
                  Text(
                    displayLabel,
                    style: TextStyle(
                      fontSize: 32,
                      fontWeight: FontWeight.bold,
                      color: riskColor,
                    ),
                  ),
                  const SizedBox(height: 8),
                  if (!isUnknown)
                    Text(
                      'Confidence: ${(summary.confidenceScore * 100).toStringAsFixed(1)}%',
                      style: const TextStyle(fontSize: 18, color: Colors.black87),
                    )
                  else
                    const Text(
                      'Deterministic Safety Gate Active',
                      style: TextStyle(fontSize: 16, color: Colors.black54, fontWeight: FontWeight.w500),
                    ),
                ],
              ),
            ),
            
            const SizedBox(height: 24),
            
            // --- 2. Middle Section: Risk Badge ---
            Center(
              child: Chip(
                padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                label: Text(
                  isUnknown ? 'SAFETY SHIELD ACTIVE' : '${summary.riskLevel.toUpperCase()} RISK',
                  style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 16),
                ),
                backgroundColor: riskColor,
              ),
            ),

            const SizedBox(height: 40),
            
            // --- 3. Explanation Section ---
            Text(
              isUnknown ? 'Refusal Rationale' : 'AI Reasoning',
              style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold, color: Colors.black87),
            ),
            const SizedBox(height: 12),
            Container(
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                color: Colors.grey.shade50,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: Colors.grey.shade200),
              ),
              child: Text(
                summary.reasoningMessage,
                style: const TextStyle(fontSize: 16, height: 1.6, color: Colors.black87),
              ),
            ),

            const SizedBox(height: 32),

            // --- 4. Recommendation Section ---
            Text(
              isUnknown ? 'Action Required' : 'Clinical Recommendation',
              style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold, color: Colors.black87),
            ),
            const SizedBox(height: 12),
            Container(
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                color: isUnknown ? Colors.red.shade50 : Colors.blue.shade50,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: isUnknown ? Colors.red.shade100 : Colors.blue.shade100),
              ),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Icon(
                    isUnknown ? Icons.report_problem_rounded : Icons.medical_information, 
                    color: isUnknown ? Colors.red.shade700 : Colors.blue, 
                    size: 28
                  ),
                  const SizedBox(width: 16),
                  Expanded(
                    child: Text(
                      summary.recommendation,
                      style: const TextStyle(fontSize: 16, height: 1.5, color: Colors.black87),
                    ),
                  ),
                ],
              ),
            ),

            const SizedBox(height: 64),

            // --- 5. Bottom Section: Actions ---
            ElevatedButton(
              onPressed: () {
                provider.reset();
                Navigator.of(context).pushReplacementNamed(AppRoutes.monitoring);
              },
              style: ElevatedButton.styleFrom(
                backgroundColor: riskColor,
                foregroundColor: Colors.white,
                padding: const EdgeInsets.symmetric(vertical: 18),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(12),
                ),
              ),
              child: const Text('Record New ECG', style: TextStyle(fontSize: 18)),
            ),
            const SizedBox(height: 12),
            OutlinedButton(
              onPressed: () {
                provider.reset();
                if (Navigator.of(context).canPop()) {
                  Navigator.of(context).pop();
                } else {
                  Navigator.of(context).pushReplacementNamed(AppRoutes.home);
                }
              },
              style: OutlinedButton.styleFrom(
                foregroundColor: Colors.blueGrey.shade700,
                side: BorderSide(color: Colors.blueGrey.shade200, width: 1.5),
                padding: const EdgeInsets.symmetric(vertical: 18),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(12),
                ),
              ),
              child: const Text('Back to Main Menu', style: TextStyle(fontSize: 18)),
            ),
          ],
        ),
      ),
    );
  }
}
