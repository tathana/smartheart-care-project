import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../models/session_model.dart'; // [NEW] Import
import '../routes/app_routes.dart';
import '../services/sync_service.dart'; // [NEW] Import
import '../services/network_service.dart'; // [NEW] Import
import '../widgets/bottom_nav.dart';
import '../providers/auth_provider.dart';
import '../providers/session_provider.dart';

class HistoryScreen extends StatefulWidget { // [FIX] Convert to StatefulWidget for local state if needed (not strictly needed but good for refresh)
  const HistoryScreen({super.key});

  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> {

  Color _resultColor(String result) {
    switch (result) {
      case 'Normal':
        return Colors.green.shade600; 
      case 'Tachycardia':
        return Colors.orange.shade700;
      case 'Bradycardia':
        return Colors.blue.shade700;
      default:
        return Colors.grey;
    }
  }

  @override
  void initState() {
    super.initState();
    // Load sessions when widget builds
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final sessionProvider = Provider.of<SessionProvider>(context, listen: false);
      final authProvider = Provider.of<AuthProvider>(context, listen: false);
      final userId = authProvider.currentUser?.id;

      if (userId != null && sessionProvider.sessions.isEmpty && !sessionProvider.isLoading) {
        sessionProvider.loadSessions(userId);
      }
    });
  }

  Future<void> _refreshSessions() async {
      final sessionProvider = Provider.of<SessionProvider>(context, listen: false);
      final authProvider = Provider.of<AuthProvider>(context, listen: false);
      final userId = authProvider.currentUser?.id;
      if (userId != null) {
        await sessionProvider.loadSessions(userId);
      }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('History')),
      bottomNavigationBar: const BottomNav(currentIndex: 1),
      body: Consumer2<AuthProvider, SessionProvider>(
        builder: (context, authProvider, sessionProvider, child) {
          final userId = authProvider.currentUser?.id;

          if (userId == null) {
            return const Center(child: Text("Please login to view history"));
          }

          if (sessionProvider.isLoading && sessionProvider.sessions.isEmpty) {
            return const Center(child: CircularProgressIndicator());
          }

          if (sessionProvider.error != null) {
             return Center(
               child: Column(
                 mainAxisAlignment: MainAxisAlignment.center,
                 children: [
                   Text("Error: ${sessionProvider.error}"),
                   ElevatedButton(
                     onPressed: _refreshSessions,
                     child: const Text("Retry"),
                   )
                 ],
               ),
             );
          }

          final sessions = sessionProvider.sessions;

          if (sessions.isEmpty) {
            return Center(
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  const Icon(Icons.history, size: 64, color: Colors.grey),
                  const SizedBox(height: 16),
                  const Text(
                    'No session recorded',
                    style: TextStyle(color: Colors.grey, fontSize: 18),
                  ),
                  const SizedBox(height: 16),
                  ElevatedButton(
                    onPressed: _refreshSessions, 
                    child: const Text("Refresh")
                  ),
                ],
              ),
            );
          }

          return RefreshIndicator(
            onRefresh: _refreshSessions,
            child: ListView.builder(
              itemCount: sessions.length,
              padding: const EdgeInsets.all(16),
              itemBuilder: (context, index) {
                final session = sessions[index];

                final result = session.signalQuality == 'Good' || session.signalQuality == 'Normal' || session.signalQuality == 'Excellent' ? 'Normal' : 'review required'; 
                // Placeholder logic, can be improved.
                // Keeping existing "Normal" color logic for now.

                final date = session.timestamp.substring(0, 10);
                final durationVal =
                    "${(session.durationSeconds ~/ 60).toString().padLeft(2, '0')}:${(session.durationSeconds % 60).toString().padLeft(2, '0')}";
                final avgHR = session.averageHeartRate;

                // Sync Icon Logic
                Widget syncIcon;
                VoidCallback? onRetry;
                bool isRetrying = session.syncStatus == SessionSyncStatus.syncing;
                
                switch (session.syncStatus) {
                  case SessionSyncStatus.synced:
                    syncIcon = const Icon(Icons.cloud_done, color: Colors.blue);
                    break;
                  case SessionSyncStatus.syncing:
                    syncIcon = const SizedBox(
                      width: 24, 
                      height: 24, 
                      child: CircularProgressIndicator(strokeWidth: 2),
                    );
                    break;
                  case SessionSyncStatus.error:
                    syncIcon = const Icon(Icons.error_outline, color: Colors.red);
                    onRetry = () {
                      if (!NetworkService.instance.isOnline) {
                         ScaffoldMessenger.of(context).showSnackBar(
                           const SnackBar(content: Text("Cannot retry while offline")),
                         );
                         return;
                      }
                      SyncService.instance.syncSessionById(session.sessionId, session.userId);
                    };
                    break;
                  case SessionSyncStatus.pending:
                  default:
                    syncIcon = const Icon(Icons.cloud_upload, color: Colors.grey);
                    // Allow manual trigger even if pending (e.g. stuck)
                    onRetry = () {
                       debugPrint('UI: Retry tapped for sessionId=${session.sessionId}'); // [LOG] Retry
                       if (!NetworkService.instance.isOnline) {
                         ScaffoldMessenger.of(context).showSnackBar(
                           const SnackBar(content: Text("Cannot retry while offline")),
                         );
                         return;
                      }
                      SyncService.instance.syncSessionById(session.sessionId, session.userId);
                    };
                    break;
                }

                return Card(
                  elevation: 2,
                  margin: const EdgeInsets.only(bottom: 16),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(20),
                    side: BorderSide(color: Colors.grey.shade200),
                  ),
                  child: InkWell(
                    borderRadius: BorderRadius.circular(20),
                    onTap: () {
                      Navigator.pushNamed(
                        context,
                        AppRoutes.sessionDetail,
                        arguments: {
                          'sessionId': session.sessionId,
                          'userId': session.userId,
                          'timestamp': session.timestamp,
                          'date': date,
                          'durationSeconds': session.durationSeconds,
                          'avgHR': avgHR,
                          'result': session.signalQuality, // pass raw quality
                          'ecgData': session.ecgSamples,
                          'samplingRate': session.samplingRate,
                          'windowResults': session.windowResults,
                          'exported': session.exported,
                          'healthNote': session.healthNote, // pass note content
                          'healthNoteId': session.healthNoteId, // pass note id
                          'hrvHrAvg': session.hrvHrAvg,
                          'hrvRmssd': session.hrvRmssd,
                          'hrvSdnn': session.hrvSdnn,
                          'hrvMeanRr': session.hrvMeanRr,
                          'hrvCvRr': session.hrvCvRr,
                          'aiLabel': session.aiLabel,
                          'aiConfidence': session.aiConfidence,
                        },
                      );
                    },
                    child: Padding(
                      padding: const EdgeInsets.all(20),
                      child: Column( // Main Column for Card Content
                        children: [
                          Row(
                            children: [
                              Container(
                                padding: const EdgeInsets.all(16),
                                decoration: BoxDecoration(
                                  color: _resultColor(result).withOpacity(0.1),
                                  shape: BoxShape.circle,
                                ),
                                child: Icon(
                                  Icons.favorite,
                                  color: _resultColor(result),
                                  size: 32,
                                ),
                              ),
                              const SizedBox(width: 20),
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      'Date: $date',
                                      style: const TextStyle(
                                        fontSize: 18,
                                        fontWeight: FontWeight.bold,
                                        color: Colors.black87,
                                      ),
                                    ),
                                    const SizedBox(height: 8),
                                    Text(
                                      '$durationVal • HR: $avgHR bpm',
                                      style: TextStyle(
                                        fontSize: 16,
                                        color: Colors.grey.shade600,
                                        height: 1.4,
                                      ),
                                    ),
                                    if (session.aiLabel != null) ...[
                                      const SizedBox(height: 6),
                                      Row(
                                        children: [
                                          Builder(
                                            builder: (context) {
                                              final label = session.aiLabel!;
                                              final isNormal = label.toLowerCase() == 'normal';
                                              final isUnknown = label.toLowerCase() == 'unknown';
                                              
                                              final String displayLabel = isUnknown ? 'Analysis Refused' : label;
                                              final Color badgeBg = isUnknown 
                                                  ? Colors.grey.shade100 
                                                  : (isNormal ? Colors.green.shade50 : Colors.orange.shade50);
                                              final Color badgeBorder = isUnknown
                                                  ? Colors.grey.shade300
                                                  : (isNormal ? Colors.green.shade200 : Colors.orange.shade200);
                                              final Color textCol = isUnknown
                                                  ? Colors.grey.shade700
                                                  : (isNormal ? Colors.green.shade700 : Colors.orange.shade800);

                                              return Container(
                                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                                                decoration: BoxDecoration(
                                                  color: badgeBg,
                                                  borderRadius: BorderRadius.circular(8),
                                                  border: Border.all(color: badgeBorder),
                                                ),
                                                child: Text(
                                                  displayLabel,
                                                  style: TextStyle(
                                                    fontSize: 12,
                                                    fontWeight: FontWeight.bold,
                                                    color: textCol,
                                                  ),
                                                ),
                                              );
                                            }
                                          ),
                                          if (session.aiConfidence != null && session.aiLabel!.toLowerCase() != 'unknown') ...[
                                            const SizedBox(width: 8),
                                            Text(
                                              'Certainty: ${(session.aiConfidence! * 100).toStringAsFixed(1)}%',
                                              style: TextStyle(
                                                fontSize: 12,
                                                color: Colors.grey.shade500,
                                                fontWeight: FontWeight.w500,
                                              ),
                                            ),
                                          ],
                                        ],
                                      ),
                                    ],
                                  ],
                                ),
                              ),
                              // Sync Status / Retry Button
                              Column(
                                children: [
                                  if (onRetry != null && !isRetrying)
                                    IconButton(
                                      icon: const Icon(Icons.refresh), 
                                      tooltip: "Retry Upload",
                                      onPressed: onRetry,
                                    ),
                                  syncIcon,
                                  if (session.syncStatus == SessionSyncStatus.error)
                                    const Text("Error", style: TextStyle(fontSize: 10, color: Colors.red)),
                                ],
                              )
                            ],
                          ),
                        ],
                      ),
                    ),
                  ),
                );
              },
            ),
          );
        },
      ),
    );
  }
}
