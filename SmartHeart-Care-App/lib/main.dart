import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';
import 'package:firebase_core/firebase_core.dart';
import 'firebase_options.dart';

import 'routes/app_routes.dart';
import 'ecg_quality/ecg_quality_model.dart';
import 'providers/auth_provider.dart';
import 'providers/bluetooth_provider.dart';
import 'providers/session_provider.dart';
import 'providers/monitoring_provider.dart';
import 'repositories/sqlite_user_repository.dart';
import 'repositories/sqlite_session_repository.dart';
import 'services/sync_service.dart';

// ECG AI Feature
import 'core/api/api_client.dart';
import 'features/ecg/data/services/ecg_api_service.dart';
import 'features/ecg/data/repositories/ecg_repository.dart';
import 'features/ecg/presentation/providers/ecg_provider.dart';
import 'features/ecg/presentation/screens/upload_screen.dart';

late EcgQualityModel ecgQualityModel;

void main() async {
  WidgetsFlutterBinding.ensureInitialized();

  // ✅ Initialize Firebase (ปลอดภัย ไม่กระทบของเดิม)
  await Firebase.initializeApp(
    options: DefaultFirebaseOptions.currentPlatform,
  );

  // Initialize Sync Service
  SyncService.instance.init();

  ecgQualityModel = EcgQualityModel();
  try {
    await ecgQualityModel.load(); // load AI model once
  } catch (e) {
    debugPrint('ECG Quality model load failed: $e');
  }

  runApp(const SmartHeartCareApp());
}

class SmartHeartCareApp extends StatelessWidget {
  const SmartHeartCareApp({super.key});

  @override
  Widget build(BuildContext context) {
    // Lock orientation to portrait
    SystemChrome.setPreferredOrientations([
      DeviceOrientation.portraitUp,
      DeviceOrientation.portraitDown,
    ]);

    return MultiProvider(
      providers: [
        ChangeNotifierProvider(
          create: (_) => AuthProvider(SqliteUserRepository()),
        ),
        ChangeNotifierProvider(create: (_) => BluetoothProvider()),
        ChangeNotifierProvider(
          create: (_) => SessionProvider(SqliteSessionRepository()),
        ),
        ChangeNotifierProvider(create: (_) => MonitoringProvider()),
        // Injecting the new ECG AI Provider
        ChangeNotifierProvider(
          create: (_) => EcgProvider(
            EcgRepository(EcgApiService(ApiClient())),
          ),
        ),
      ],
      child: MaterialApp(
        title: 'SmartHeart Care',
        debugShowCheckedModeBanner: false,
        theme: ThemeData(
          colorScheme: ColorScheme.fromSeed(
            seedColor: Colors.blue,
            primary: Colors.blue.shade800,
            surface: Colors.white,
          ),
          useMaterial3: true,
          scaffoldBackgroundColor: Colors.white,
          textTheme: const TextTheme(
            bodyMedium: TextStyle(fontSize: 18, color: Colors.black87),
            bodyLarge: TextStyle(fontSize: 20, color: Colors.black87),
            titleMedium: TextStyle(fontSize: 20, fontWeight: FontWeight.w600),
            titleLarge: TextStyle(
              fontSize: 24,
              fontWeight: FontWeight.bold,
              color: Colors.black,
            ),
          ),
          elevatedButtonTheme: ElevatedButtonThemeData(
            style: ElevatedButton.styleFrom(
              padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
              minimumSize: const Size(double.infinity, 60),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(16),
              ),
              textStyle: const TextStyle(
                fontSize: 20,
                fontWeight: FontWeight.bold,
              ),
            ),
          ),
          inputDecorationTheme: const InputDecorationTheme(
            filled: true,
            fillColor: Color(0xFFF5F5F5),
            contentPadding: EdgeInsets.symmetric(horizontal: 20, vertical: 20),
            labelStyle: TextStyle(fontSize: 18, color: Colors.black54),
            floatingLabelStyle: TextStyle(fontSize: 20, color: Colors.blue),
            border: OutlineInputBorder(
              borderRadius: BorderRadius.all(Radius.circular(12)),
              borderSide: BorderSide(width: 1.5),
            ),
            enabledBorder: OutlineInputBorder(
              borderRadius: BorderRadius.all(Radius.circular(12)),
              borderSide: BorderSide(color: Colors.grey, width: 1.5),
            ),
          ),
        ),
        initialRoute: AppRoutes.login,
        routes: AppRoutes.routes,
      ),
    );
  }
}
