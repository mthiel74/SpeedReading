import 'package:flutter/material.dart';
import '../logic/quiz_generator.dart';

class QuizScreen extends StatefulWidget {
  final List<QuizQuestion> questions;

  const QuizScreen({super.key, required this.questions});

  @override
  State<QuizScreen> createState() => _QuizScreenState();
}

class _QuizScreenState extends State<QuizScreen> {
  int _currentIdx = 0;
  int _score = 0;
  bool _finished = false;

  void _answer(String selected) {
    if (selected == widget.questions[_currentIdx].answer) {
      _score++;
    }

    if (_currentIdx < widget.questions.length - 1) {
      setState(() => _currentIdx++);
    } else {
      setState(() => _finished = true);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (widget.questions.isEmpty) {
      return Scaffold(
        appBar: AppBar(title: const Text("Quiz")),
        body: const Center(child: Text("Not enough text to generate a quiz.")),
      );
    }

    if (_finished) {
      return Scaffold(
        appBar: AppBar(title: const Text("Results")),
        body: Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Text("Score: $_score / ${widget.questions.length}",
                  style: const TextStyle(fontSize: 32, fontWeight: FontWeight.bold)),
              const SizedBox(height: 20),
              Text(_score / widget.questions.length > 0.8
                  ? "Excellent comprehension!"
                  : "Try reading a bit slower next time.",
                  style: const TextStyle(color: Colors.grey)),
              const SizedBox(height: 40),
              ElevatedButton(
                onPressed: () => Navigator.pop(context),
                child: const Text("Back to Reader"),
              )
            ],
          ),
        ),
      );
    }

    final q = widget.questions[_currentIdx];

    return Scaffold(
      appBar: AppBar(title: Text("Question ${_currentIdx + 1}/${widget.questions.length}")),
      body: Padding(
        padding: const EdgeInsets.all(20.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text("Fill in the blank:", style: TextStyle(color: Colors.grey)),
            const SizedBox(height: 20),
            Text(q.question, style: const TextStyle(fontSize: 22, height: 1.5)),
            const Spacer(),
            ...q.options.map((opt) => Padding(
              padding: const EdgeInsets.only(bottom: 12.0),
              child: ElevatedButton(
                style: ElevatedButton.styleFrom(
                  padding: const EdgeInsets.symmetric(vertical: 16),
                  backgroundColor: Colors.grey[800],
                ),
                onPressed: () => _answer(opt),
                child: Text(opt, style: const TextStyle(fontSize: 18)),
              ),
            )),
            const Spacer(),
          ],
        ),
      ),
    );
  }
}