import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../services/network_service.dart';
import '../providers/auth_provider.dart';

class StatusHeaderBar extends StatelessWidget {
  const StatusHeaderBar({super.key});

  @override
  Widget build(BuildContext context) {
    return ValueListenableBuilder<bool>(
      valueListenable: NetworkService.instance.isOnlineNotifier,
      builder: (context, isOnline, child) {
        return Container(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
          color: Colors.white,
          child: Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              // Online/Offline Indicator
              Row(
                children: [
                  Container(
                    width: 10,
                    height: 10,
                    decoration: BoxDecoration(
                      color: isOnline ? Colors.green : Colors.red,
                      shape: BoxShape.circle,
                    ),
                  ),
                  const SizedBox(width: 8),
                  Text(
                    isOnline ? "Online" : "Offline",
                    style: TextStyle(
                      fontWeight: FontWeight.bold,
                      color: isOnline ? Colors.green.shade700 : Colors.red.shade700,
                    ),
                  ),
                ],
              ),

              // Cloud Status
              Consumer<AuthProvider>(
                builder: (context, auth, _) {
                  final user = auth.currentUser;
                  final isCloudLinked = user?.firebaseUid != null && user?.cloudLinkStatus == 'linked';

                  return Row(
                    children: [
                      Icon(
                        isCloudLinked ? Icons.cloud_done : Icons.cloud_off,
                        size: 16,
                        color: isCloudLinked ? Colors.blue : Colors.grey,
                      ),
                      const SizedBox(width: 6),
                      Text(
                        isCloudLinked ? "Cloud Linked" : "Local Account",
                        style: TextStyle(
                          fontSize: 12,
                          color: isCloudLinked ? Colors.blue.shade700 : Colors.grey.shade600,
                          fontWeight: FontWeight.w500,
                        ),
                      ),
                    ],
                  );
                },
              ),
            ],
          ),
        );
      },
    );
  }
}
