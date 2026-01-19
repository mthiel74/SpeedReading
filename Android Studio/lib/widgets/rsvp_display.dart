import 'package:flutter/material.dart';
import '../logic/orp_engine.dart';

class RSVPDisplay extends StatelessWidget {
  final String word;
  final double fontSize;

  const RSVPDisplay({
    super.key,
    required this.word,
    this.fontSize = 48
  });

  @override
  Widget build(BuildContext context) {
    if (word.isEmpty) return const SizedBox.shrink();

    int pivotIdx = ORPEngine.getPivotIndex(word).clamp(0, word.length - 1);
    String left = word.substring(0, pivotIdx);
    String pivot = word[pivotIdx];
    String right = word.substring(pivotIdx + 1);

    // Monospace font is crucial for alignment
    const String fontObj = 'Courier New';

    return Column(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        // The Guide Lines
        Container(
          height: 20,
          width: 2,
          color: Colors.red.withOpacity(0.5),
        ),

        // The Text
        RichText(
          text: TextSpan(
            style: TextStyle(
              fontFamily: fontObj,
              fontSize: fontSize,
              color: Colors.white,
              fontWeight: FontWeight.bold,
            ),
            children: [
              TextSpan(text: left),
              TextSpan(
                text: pivot,
                style: const TextStyle(color: Colors.red),
              ),
              TextSpan(text: right),
            ],
          ),
          textAlign: TextAlign.center,
          maxLines: 1,
          overflow: TextOverflow.visible,
          softWrap: false,
        ),

        // Bottom Guide Line
        Container(
          height: 20,
          width: 2,
          color: Colors.red.withOpacity(0.5),
        ),
      ],
    );
  }
}