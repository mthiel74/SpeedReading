import 'package:flutter/material.dart';
import 'screens/reader_screen.dart';

void main() {
  runApp(const SpeedReaderApp());
}

class SpeedReaderApp extends StatelessWidget {
  const SpeedReaderApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'SpeedReader',
      debugShowCheckedModeBanner: false,
      theme: ThemeData.dark().copyWith(
        primaryColor: Colors.redAccent,
        scaffoldBackgroundColor: const Color(0xFF121212),
        colorScheme: const ColorScheme.dark(
          primary: Colors.redAccent,
          secondary: Colors.white,
        ),
      ),
      home: const ReaderScreen(),
    );
  }
}