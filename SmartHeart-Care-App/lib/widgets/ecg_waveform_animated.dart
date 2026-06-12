import 'dart:async';
import 'package:flutter/material.dart';

class AnimatedECG extends StatefulWidget {
  final bool isRunning;
  final Stream<int>? dataStream; // Receiving external stream

  const AnimatedECG({super.key, required this.isRunning, this.dataStream});

  @override
  State<AnimatedECG> createState() => _AnimatedECGState();
}

class _AnimatedECGState extends State<AnimatedECG> {
  final List<double> _points = [];
  StreamSubscription<int>? _subscription;

  @override
  void initState() {
    super.initState();
    if (widget.dataStream != null) {
      _subscribeToStream();
    }
  }

  @override
  void didUpdateWidget(covariant AnimatedECG oldWidget) {
    super.didUpdateWidget(oldWidget);

    // Re-subscribe if stream changes
    if (widget.dataStream != oldWidget.dataStream) {
      _subscription?.cancel();
      if (widget.dataStream != null) {
        _subscribeToStream();
      }
    }
  }

  void _subscribeToStream() {
    _subscription = widget.dataStream!.listen((data) {
      if (!widget.isRunning) return; // ignore data if stopped

      if (_points.length > 150) {
        // Increase buffer size for longer trace if needed, keeping 150 as original
        _points.removeAt(0);
      }

      // Scaling: Medical-standard ECG (±2000 µV)
      // Original simple scaling: data / 50.0 (commented out for revert if needed)
      // double value = data / 50.0;

      // Medical standard: matches recorded signal playback display
      double value = data / 35.0;

      _points.add(value);

      // Force repaint
      if (mounted) setState(() {});
    });
  }

  @override
  void dispose() {
    _subscription?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return ClipRect(
      child: CustomPaint(painter: _ECGPainter(_points), size: Size.infinite),
    );
  }
}

class _ECGPainter extends CustomPainter {
  final List<double> points;

  _ECGPainter(this.points);

  @override
  void paint(Canvas canvas, Size size) {
    // ===== BACKGROUND WITH GRADIENT =====
    final backgroundPaint = Paint()
      ..shader = LinearGradient(
        begin: Alignment.topLeft,
        end: Alignment.bottomRight,
        colors: [
          const Color(0xFF0F172A), // Dark blue-grey
          const Color(0xFF1E293B), // Slightly lighter
        ],
      ).createShader(Rect.fromLTWH(0, 0, size.width, size.height));

    canvas.drawRect(
      Rect.fromLTWH(0, 0, size.width, size.height),
      backgroundPaint,
    );

    // ===== GRID LINES (Medical ECG style) =====
    final gridPaint = Paint()
      ..color = Colors.white.withOpacity(0.08)
      ..strokeWidth = 0.5;

    // Vertical grid lines
    const gridSpacing = 20.0;
    for (double x = 0; x < size.width; x += gridSpacing) {
      canvas.drawLine(Offset(x, 0), Offset(x, size.height), gridPaint);
    }

    // Horizontal grid lines
    for (double y = 0; y < size.height; y += gridSpacing) {
      canvas.drawLine(Offset(0, y), Offset(size.width, y), gridPaint);
    }

    // ===== MINOR GRID LINES =====
    final minorGridPaint = Paint()
      ..color = Colors.white.withOpacity(0.03)
      ..strokeWidth = 0.3;

    const minorSpacing = 4.0;
    for (double x = 0; x < size.width; x += minorSpacing) {
      canvas.drawLine(Offset(x, 0), Offset(x, size.height), minorGridPaint);
    }

    for (double y = 0; y < size.height; y += minorSpacing) {
      canvas.drawLine(Offset(0, y), Offset(size.width, y), minorGridPaint);
    }

    // ===== BASELINE (Center Line) =====
    final baselinePaint = Paint()
      ..color = Colors.white.withOpacity(0.15)
      ..strokeWidth = 1.5;

    final midY = size.height / 2;
    canvas.drawLine(Offset(0, midY), Offset(size.width, midY), baselinePaint);

    // ===== ECG WAVEFORM =====
    if (points.isEmpty) return;

    final waveformPaint = Paint()
      ..color = Colors
          .cyanAccent // Bright cyan for better visibility
      ..strokeWidth = 2.5
      ..style = PaintingStyle.stroke
      ..strokeCap = StrokeCap.round
      ..strokeJoin = StrokeJoin.round;

    final path = Path();
    final stepX = size.width / 150;

    for (int i = 0; i < points.length; i++) {
      final x = i * stepX;
      final y = midY - points[i];

      if (i == 0) {
        path.moveTo(x, y);
      } else {
        path.lineTo(x, y);
      }
    }

    // Draw waveform with glow effect
    // Glow layer
    final glowPaint = Paint()
      ..color = Colors.cyan.withOpacity(0.2)
      ..strokeWidth = 5
      ..style = PaintingStyle.stroke
      ..strokeCap = StrokeCap.round
      ..strokeJoin = StrokeJoin.round;

    canvas.drawPath(path, glowPaint);

    // Main waveform
    canvas.drawPath(path, waveformPaint);
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => true;
}
