import 'dart:async';
import 'package:flutter/material.dart';
import 'package:file_picker/file_picker.dart';

import '../services/content_service.dart';
import '../logic/orp_engine.dart';
import '../logic/quiz_generator.dart';
import '../widgets/rsvp_display.dart';
import 'quiz_screen.dart';

class ReaderScreen extends StatefulWidget {
  const ReaderScreen({super.key});

  @override
  State<ReaderScreen> createState() => _ReaderScreenState();
}

class _ReaderScreenState extends State<ReaderScreen> {
  // State
  List<String> _words = ["Welcome", "to", "Speed", "Reader"];
  String _fullText = "Welcome to SpeedReader";
  int _currentIndex = 0;
  bool _isPlaying = false;
  double _wpm = 300;
  Timer? _timer;

  // UI State
  bool _isFocusMode = false;
  final TextEditingController _urlController = TextEditingController();

  void _loadContent(String text) {
    setState(() {
      _fullText = text;
      _words = text.split(' ');
      _currentIndex = 0;
      _isPlaying = false;
      _timer?.cancel();
    });
  }

  Future<void> _pickFile() async {
    FilePickerResult? result = await FilePicker.platform.pickFiles(
      type: FileType.custom,
      allowedExtensions: ['pdf', 'docx', 'txt'],
      withData: true,
    );

    if (result != null) {
      PlatformFile file = result.files.first;
      String text = "";

      try {
        if (file.extension == 'pdf') {
          text = ContentService.fromPdf(file.bytes!);
        } else if (file.extension == 'docx') {
          text = ContentService.fromDocx(file.bytes!);
        } else {
          text = ContentService.fromTxt(file.bytes!);
        }
        _loadContent(text);
      } catch (e) {
        _showError(e.toString());
      }
    }
  }

  Future<void> _loadUrl() async {
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text("Load URL"),
        content: TextField(
          controller: _urlController,
          decoration: const InputDecoration(hintText: "https://example.com"),
        ),
        actions: [
          TextButton(
            onPressed: () {
              Navigator.pop(ctx);
              _processUrl(_urlController.text);
            },
            child: const Text("Load"),
          )
        ],
      ),
    );
  }

  Future<void> _processUrl(String url) async {
    if (url.isEmpty) return;
    try {
      String text = await ContentService.fromUrl(url);
      _loadContent(text);
    } catch (e) {
      _showError(e.toString());
    }
  }

  void _togglePlay() {
    setState(() {
      _isPlaying = !_isPlaying;
      if (_isPlaying) {
        _runLoop();
      } else {
        _timer?.cancel();
      }
    });
  }

  void _runLoop() {
    if (_currentIndex >= _words.length) {
      _currentIndex = 0;
    }

    String currentWord = _words[_currentIndex];
    // Calculate dynamic delay based on the word content
    double baseDelayMs = 60000 / _wpm;
    double multiplier = ORPEngine.getDelayMultiplier(currentWord);
    int delay = (baseDelayMs * multiplier).round();

    _timer = Timer(Duration(milliseconds: delay), () {
      if (!mounted || !_isPlaying) return;

      setState(() {
        if (_currentIndex < _words.length - 1) {
          _currentIndex++;
          _runLoop(); // Recursive call for variable timing
        } else {
          _isPlaying = false; // End of text
        }
      });
    });
  }

  void _showError(String msg) {
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(msg)));
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: _isFocusMode ? null : AppBar(
        title: const Text("SpeedReader"),
        actions: [
          IconButton(
            icon: const Icon(Icons.quiz),
            onPressed: () {
              _timer?.cancel();
              setState(() => _isPlaying = false);
              Navigator.push(context, MaterialPageRoute(
                  builder: (_) => QuizScreen(
                      questions: QuizGenerator.generate(_fullText)
                  )
              ));
            },
          ),
          IconButton(
            icon: const Icon(Icons.fullscreen),
            onPressed: () => setState(() => _isFocusMode = !_isFocusMode),
          )
        ],
      ),
      body: Column(
        children: [
          // 1. The Reader Area
          Expanded(
            flex: 3,
            child: GestureDetector(
              onTap: _togglePlay, // Tap anywhere to pause/play
              child: Container(
                width: double.infinity,
                color: Colors.transparent, // Capture taps
                child: RSVPDisplay(word: _words[_currentIndex]),
              ),
            ),
          ),

          // 2. Controls Area (Hidden in focus mode)
          if (!_isFocusMode) ...[
            Container(
              padding: const EdgeInsets.all(20),
              color: const Color(0xFF1E1E1E),
              child: Column(
                children: [
                  // Progress Bar
                  LinearProgressIndicator(
                    value: _words.isEmpty ? 0 : _currentIndex / _words.length,
                    color: Colors.redAccent,
                    backgroundColor: Colors.grey[800],
                  ),
                  const SizedBox(height: 10),
                  Text("${_currentIndex + 1} / ${_words.length} words"),

                  const SizedBox(height: 20),

                  // WPM Slider
                  Row(
                    children: [
                      const Text("Speed: "),
                      Expanded(
                        child: Slider(
                          value: _wpm,
                          min: 100,
                          max: 1000,
                          divisions: 18,
                          label: "${_wpm.round()} WPM",
                          activeColor: Colors.redAccent,
                          onChanged: (v) => setState(() => _wpm = v),
                        ),
                      ),
                      Text("${_wpm.round()}"),
                    ],
                  ),

                  const SizedBox(height: 20),

                  // Action Buttons
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceEvenly,
                    children: [
                      _ActionButton(
                          icon: Icons.upload_file,
                          label: "File",
                          onTap: _pickFile
                      ),
                      FloatingActionButton(
                        backgroundColor: Colors.redAccent,
                        onPressed: _togglePlay,
                        child: Icon(_isPlaying ? Icons.pause : Icons.play_arrow),
                      ),
                      _ActionButton(
                          icon: Icons.link,
                          label: "URL",
                          onTap: _loadUrl
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class _ActionButton extends StatelessWidget {
  final IconData icon;
  final String label;
  final VoidCallback onTap;

  const _ActionButton({required this.icon, required this.label, required this.onTap});

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        IconButton(
            onPressed: onTap,
            icon: Icon(icon, color: Colors.white70)
        ),
        Text(label, style: const TextStyle(fontSize: 12, color: Colors.white54))
      ],
    );
  }
}