import 'package:flutter/material.dart';
import '../services/network_service.dart';

class OfflineBanner extends StatelessWidget {
  const OfflineBanner({super.key});

  @override
  Widget build(BuildContext context) {
    return ValueListenableBuilder<bool>(
      valueListenable: NetworkService.instance.isOnlineNotifier,
      builder: (context, isOnline, child) {
         if (isOnline) return const SizedBox.shrink();

         return Container(
           width: double.infinity,
           padding: const EdgeInsets.symmetric(vertical: 4),
           color: Colors.red.shade50,
           child: Row(
             mainAxisAlignment: MainAxisAlignment.center,
             children: [
               Icon(Icons.wifi_off, size: 14, color: Colors.red.shade700),
               const SizedBox(width: 8),
               Text(
                 "Offline Mode - Data will sync when online",
                 style: TextStyle(
                   color: Colors.red.shade700,
                   fontSize: 12,
                 ),
               ),
             ],
           ),
         );
      },
    );
  }
}
