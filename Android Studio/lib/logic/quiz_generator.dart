import 'dart:math';

class QuizQuestion {
  final String question; // The sentence with a blank
  final String answer;   // The correct word
  final List<String> options; // Multiple choice options

  QuizQuestion({required this.question, required this.answer, required this.options});
}

class QuizGenerator {
  static List<QuizQuestion> generate(String fullText) {
    List<QuizQuestion> quiz = [];
    // Split into sentences
    List<String> sentences = fullText.split(RegExp(r'(?<=[.!?])\s+'));
    sentences.removeWhere((s) => s.length < 20); // Remove short fragments

    final random = Random();

    // Generate up to 5 questions
    int count = 0;
    for (var sentence in sentences) {
      if (count >= 5) break;

      List<String> words = sentence.split(' ');
      // Find suitable candidate words (length > 4)
      List<int> candidates = [];
      for (int i = 0; i < words.length; i++) {
        String clean = words[i].replaceAll(RegExp(r'[^\w]'), '');
        if (clean.length > 4) candidates.add(i);
      }

      if (candidates.isNotEmpty) {
        // Pick a random word to hide
        int hideIdx = candidates[random.nextInt(candidates.length)];
        String answer = words[hideIdx].replaceAll(RegExp(r'[^\w]'), ''); // Store clean answer

        // Create the blanked sentence
        List<String> questionWords = List.from(words);
        questionWords[hideIdx] = "______";

        // Generate wrong options from the text itself
        Set<String> options = {answer};
        while (options.length < 4) {
          String randomWord = words[random.nextInt(words.length)].replaceAll(RegExp(r'[^\w]'), '');
          if (randomWord.length > 3 && randomWord != answer) {
            options.add(randomWord);
          }
          // Failsafe for short texts
          if (options.length < 4 && random.nextInt(10) > 8) options.add("Delivery");
        }

        quiz.add(QuizQuestion(
          question: questionWords.join(" "),
          answer: answer,
          options: options.toList()..shuffle(),
        ));
        count++;
      }
    }
    return quiz;
  }
}