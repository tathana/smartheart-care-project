class Endpoints {
  // ═══════════════════════════════════════════════════════════
  // 🔧 ENVIRONMENT CONFIGURATION
  // เปลี่ยนแค่ _env เพื่อสลับโหมด ไม่ต้องแก้อื่น
  // ═══════════════════════════════════════════════════════════

  static const _Env _env = _Env.cloud; // ← เปลี่ยนตรงนี้

  static String get baseUrl {
    switch (_env) {
      case _Env.usb:
        // USB สาย + adb reverse tcp:8000 tcp:8000
        return 'http://127.0.0.1:8000';

      case _Env.wifi:
        // WiFi เดียวกัน — ใส่ IP คอมพิวเตอร์ที่นี่
        return 'http://192.168.1.187:8000';

      case _Env.cloud:
        // Production Cloud (อนาคต)
        return 'https://smartheart-care.duckdns.org';
    }
  }

  // ═══════════════════════════════════════════════════════════
  // API Endpoints
  // ═══════════════════════════════════════════════════════════
  static const String uploadSession = '/v1/sessions';
  static String getAnalysis(String sessionId) => '/v1/analysis/$sessionId';
  static String getProcessingStatus(String sessionId) => '/v1/sessions/$sessionId/status';
}

enum _Env { usb, wifi, cloud }
