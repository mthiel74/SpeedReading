#!/usr/bin/env python3
"""
Speed Reader - RSVP (Rapid Serial Visual Presentation) Application
Implements the Optimal Recognition Point (ORP) algorithm for speed reading.
"""

import tkinter as tk
from tkinter import filedialog, ttk
import re
import threading
import time

# Optional imports for document support
try:
    from pypdf import PdfReader
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False

try:
    from docx import Document
    DOCX_SUPPORT = True
except ImportError:
    DOCX_SUPPORT = False


class SpeedReader:
    """Main Speed Reader application using Tkinter."""

    # Colors
    BG_COLOR = "#000000"
    TEXT_COLOR = "#FFFFFF"
    PIVOT_COLOR = "#FF0000"
    ACCENT_COLOR = "#333333"

    # Button colors - lighter background with dark text for readability
    BTN_BG = "#E0E0E0"
    BTN_FG = "#1A1A1A"
    BTN_ACTIVE_BG = "#CCCCCC"
    # Disabled buttons: still visible but muted to show they're inactive
    BTN_DISABLED_FG = "#666666"

    def __init__(self, root):
        self.root = root
        self.root.title("Speed Reader - RSVP")
        self.root.configure(bg=self.BG_COLOR)
        self.root.geometry("900x650")
        self.root.minsize(700, 550)

        # State variables
        self.words = []
        self.current_index = 0
        self.is_playing = False
        self.wpm = tk.IntVar(value=300)
        self.progress_var = tk.DoubleVar(value=0)
        self.play_thread = None
        self.stop_event = threading.Event()

        self._setup_ui()
        self._bind_keys()

    def _setup_ui(self):
        """Set up the user interface."""
        # Main container
        main_frame = tk.Frame(self.root, bg=self.BG_COLOR)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        # Top controls frame
        controls_frame = tk.Frame(main_frame, bg=self.BG_COLOR)
        controls_frame.pack(fill=tk.X, pady=(0, 20))

        # Load file button
        self.load_btn = tk.Button(
            controls_frame,
            text="Load File",
            command=self._load_file,
            bg=self.BTN_BG,
            fg=self.BTN_FG,
            activebackground=self.BTN_ACTIVE_BG,
            activeforeground=self.BTN_FG,
            disabledforeground=self.BTN_DISABLED_FG,
            font=("Helvetica", 12, "bold"),
            padx=20,
            pady=8,
            relief=tk.RAISED,
            borderwidth=1,
            cursor="hand2"
        )
        self.load_btn.pack(side=tk.LEFT)

        # Play/Pause button
        self.play_btn = tk.Button(
            controls_frame,
            text="Play",
            command=self._toggle_play,
            bg=self.BTN_BG,
            fg=self.BTN_FG,
            activebackground=self.BTN_ACTIVE_BG,
            activeforeground=self.BTN_FG,
            disabledforeground=self.BTN_DISABLED_FG,
            font=("Helvetica", 12, "bold"),
            padx=20,
            pady=8,
            relief=tk.RAISED,
            borderwidth=1,
            cursor="hand2",
            state=tk.DISABLED
        )
        self.play_btn.pack(side=tk.LEFT, padx=(10, 0))

        # Reset button
        self.reset_btn = tk.Button(
            controls_frame,
            text="Reset",
            command=self._reset,
            bg=self.BTN_BG,
            fg=self.BTN_FG,
            activebackground=self.BTN_ACTIVE_BG,
            activeforeground=self.BTN_FG,
            disabledforeground=self.BTN_DISABLED_FG,
            font=("Helvetica", 12, "bold"),
            padx=20,
            pady=8,
            relief=tk.RAISED,
            borderwidth=1,
            cursor="hand2",
            state=tk.DISABLED
        )
        self.reset_btn.pack(side=tk.LEFT, padx=(10, 0))

        # WPM display
        self.wpm_label = tk.Label(
            controls_frame,
            text=f"WPM: {self.wpm.get()}",
            bg=self.BG_COLOR,
            fg=self.TEXT_COLOR,
            font=("Helvetica", 12)
        )
        self.wpm_label.pack(side=tk.RIGHT)

        # WPM slider
        style = ttk.Style()
        style.theme_use('default')
        style.configure(
            "Custom.Horizontal.TScale",
            background=self.BG_COLOR,
            troughcolor=self.ACCENT_COLOR
        )

        self.wpm_slider = ttk.Scale(
            controls_frame,
            from_=60,
            to=1000,
            orient=tk.HORIZONTAL,
            variable=self.wpm,
            command=self._update_wpm_label,
            style="Custom.Horizontal.TScale",
            length=200
        )
        self.wpm_slider.pack(side=tk.RIGHT, padx=(0, 10))

        wpm_min_label = tk.Label(
            controls_frame,
            text="60",
            bg=self.BG_COLOR,
            fg="#666666",
            font=("Helvetica", 10)
        )
        wpm_min_label.pack(side=tk.RIGHT, padx=(0, 5))

        # Word display area (centered)
        display_frame = tk.Frame(main_frame, bg=self.BG_COLOR)
        display_frame.pack(fill=tk.BOTH, expand=True)

        # Center alignment guide (vertical line)
        self.canvas = tk.Canvas(
            display_frame,
            bg=self.BG_COLOR,
            highlightthickness=0
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # Font for word display
        self.word_font = ("Courier New", 48, "bold")

        # Create canvas text items for precise positioning
        # Left part: anchor=E (east) so text extends left from anchor point
        self.left_text = self.canvas.create_text(
            0, 0,
            text="",
            fill=self.TEXT_COLOR,
            font=self.word_font,
            anchor=tk.E
        )

        # Pivot letter: anchor=CENTER so it's exactly centered on anchor point
        self.pivot_text = self.canvas.create_text(
            0, 0,
            text="",
            fill=self.PIVOT_COLOR,
            font=self.word_font,
            anchor=tk.CENTER
        )

        # Right part: anchor=W (west) so text extends right from anchor point
        self.right_text = self.canvas.create_text(
            0, 0,
            text="",
            fill=self.TEXT_COLOR,
            font=self.word_font,
            anchor=tk.W
        )

        # Draw center guide line and position text
        self.canvas.bind("<Configure>", self._draw_guide)

        # Progress bar frame
        progress_frame = tk.Frame(main_frame, bg=self.BG_COLOR)
        progress_frame.pack(fill=tk.X, pady=(20, 0))

        # Progress bar (custom canvas for clickable seek)
        self.progress_canvas = tk.Canvas(
            progress_frame,
            height=20,
            bg=self.ACCENT_COLOR,
            highlightthickness=0,
            cursor="hand2"
        )
        self.progress_canvas.pack(fill=tk.X)
        self.progress_canvas.bind("<Button-1>", self._seek)
        self.progress_canvas.bind("<B1-Motion>", self._seek)

        # Progress indicator
        self.progress_rect = self.progress_canvas.create_rectangle(
            0, 0, 0, 20, fill=self.PIVOT_COLOR, outline=""
        )

        # Status bar
        status_frame = tk.Frame(main_frame, bg=self.BG_COLOR)
        status_frame.pack(fill=tk.X, pady=(10, 0))

        self.status_label = tk.Label(
            status_frame,
            text="Load a file to begin",
            bg=self.BG_COLOR,
            fg="#666666",
            font=("Helvetica", 10)
        )
        self.status_label.pack(side=tk.LEFT)

        self.word_count_label = tk.Label(
            status_frame,
            text="",
            bg=self.BG_COLOR,
            fg="#666666",
            font=("Helvetica", 10)
        )
        self.word_count_label.pack(side=tk.RIGHT)

        # Text input area
        text_input_frame = tk.Frame(main_frame, bg=self.BG_COLOR)
        text_input_frame.pack(fill=tk.X, pady=(15, 0))

        text_label = tk.Label(
            text_input_frame,
            text="Or paste text here:",
            bg=self.BG_COLOR,
            fg="#666666",
            font=("Helvetica", 10)
        )
        text_label.pack(anchor=tk.W)

        # Text input with scrollbar
        text_container = tk.Frame(text_input_frame, bg=self.BG_COLOR)
        text_container.pack(fill=tk.X, pady=(5, 0))

        self.text_input = tk.Text(
            text_container,
            height=4,
            bg="#1a1a1a",
            fg=self.TEXT_COLOR,
            insertbackground=self.TEXT_COLOR,
            font=("Helvetica", 11),
            wrap=tk.WORD,
            relief=tk.FLAT,
            padx=10,
            pady=10
        )
        self.text_input.pack(side=tk.LEFT, fill=tk.X, expand=True)

        scrollbar = tk.Scrollbar(text_container, command=self.text_input.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.text_input.config(yscrollcommand=scrollbar.set)

        # Load text button
        self.load_text_btn = tk.Button(
            text_input_frame,
            text="Load Text",
            command=self._load_text,
            bg=self.BTN_BG,
            fg=self.BTN_FG,
            activebackground=self.BTN_ACTIVE_BG,
            activeforeground=self.BTN_FG,
            disabledforeground=self.BTN_DISABLED_FG,
            font=("Helvetica", 11, "bold"),
            padx=15,
            pady=6,
            relief=tk.RAISED,
            borderwidth=1,
            cursor="hand2"
        )
        self.load_text_btn.pack(anchor=tk.W, pady=(8, 0))

    def _bind_keys(self):
        """Bind keyboard shortcuts."""
        self.root.bind("<space>", lambda e: self._toggle_play())
        self.root.bind("<Left>", lambda e: self._step(-1))
        self.root.bind("<Right>", lambda e: self._step(1))
        self.root.bind("<Up>", lambda e: self._adjust_wpm(50))
        self.root.bind("<Down>", lambda e: self._adjust_wpm(-50))
        self.root.bind("<Control-o>", lambda e: self._load_file())
        self.root.bind("<r>", lambda e: self._reset())

    def _draw_guide(self, event=None):
        """Draw the center guide line and position text items."""
        self.canvas.delete("guide")
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()
        center_x = width // 2
        center_y = height // 2

        # Top tick
        self.canvas.create_line(
            center_x, 0, center_x, 20,
            fill=self.PIVOT_COLOR, width=2, tags="guide"
        )
        # Bottom tick
        self.canvas.create_line(
            center_x, height - 20, center_x, height,
            fill=self.PIVOT_COLOR, width=2, tags="guide"
        )

        # Calculate character width for monospace font
        # Create temporary text to measure character width
        temp = self.canvas.create_text(0, 0, text="M", font=self.word_font)
        bbox = self.canvas.bbox(temp)
        self.canvas.delete(temp)
        char_width = bbox[2] - bbox[0] if bbox else 30

        # Position text items:
        # - Left part ends just before the pivot (at center - half char width)
        # - Pivot is exactly centered
        # - Right part starts just after the pivot (at center + half char width)
        half_char = char_width // 2

        self.canvas.coords(self.left_text, center_x - half_char, center_y)
        self.canvas.coords(self.pivot_text, center_x, center_y)
        self.canvas.coords(self.right_text, center_x + half_char, center_y)

    @staticmethod
    def get_pivot_index(word: str) -> int:
        """
        Calculate the Optimal Recognition Point (ORP) index for a word.

        Args:
            word: The word to analyze

        Returns:
            The index of the pivot letter
        """
        # Remove any punctuation for length calculation
        clean_word = re.sub(r'[^\w]', '', word)
        length = len(clean_word)

        if length <= 1:
            return 0
        elif length <= 5:
            return 1
        elif length <= 9:
            return 2
        elif length <= 13:
            return 3
        else:
            return 4

    @staticmethod
    def get_delay_multiplier(word: str) -> float:
        """
        Calculate delay multiplier based on word characteristics.

        Args:
            word: The word to analyze

        Returns:
            Multiplier for the base delay
        """
        multiplier = 1.0

        # Check for sentence-ending punctuation
        if word and word[-1] in '.!?;':
            multiplier *= 1.5

        # Check for long words
        clean_word = re.sub(r'[^\w]', '', word)
        if len(clean_word) > 10:
            multiplier *= 1.2

        return multiplier

    def _display_word(self, word: str):
        """Display a word with the pivot letter highlighted."""
        if not word:
            self.canvas.itemconfig(self.left_text, text="")
            self.canvas.itemconfig(self.pivot_text, text="")
            self.canvas.itemconfig(self.right_text, text="")
            return

        pivot_idx = self.get_pivot_index(word)

        # Ensure pivot index doesn't exceed word length
        pivot_idx = min(pivot_idx, len(word) - 1)

        left_part = word[:pivot_idx]
        pivot_char = word[pivot_idx]
        right_part = word[pivot_idx + 1:]

        self.canvas.itemconfig(self.left_text, text=left_part)
        self.canvas.itemconfig(self.pivot_text, text=pivot_char)
        self.canvas.itemconfig(self.right_text, text=right_part)

    def _update_progress(self):
        """Update the progress bar."""
        if not self.words:
            return

        progress = self.current_index / len(self.words)
        width = self.progress_canvas.winfo_width()
        self.progress_canvas.coords(
            self.progress_rect,
            0, 0, width * progress, 20
        )

        self.word_count_label.config(
            text=f"{self.current_index + 1} / {len(self.words)}"
        )

    def _update_wpm_label(self, value=None):
        """Update the WPM label."""
        self.wpm_label.config(text=f"WPM: {int(float(self.wpm.get()))}")

    def _adjust_wpm(self, delta):
        """Adjust WPM by delta."""
        new_wpm = max(60, min(1000, self.wpm.get() + delta))
        self.wpm.set(new_wpm)
        self._update_wpm_label()

    def _load_file(self):
        """Load a text file."""
        filetypes = [("Text files", "*.txt")]
        if PDF_SUPPORT:
            filetypes.append(("PDF files", "*.pdf"))
        if DOCX_SUPPORT:
            filetypes.append(("Word documents", "*.docx"))
        filetypes.append(("All files", "*.*"))

        filepath = filedialog.askopenfilename(
            title="Select a file",
            filetypes=filetypes
        )

        if not filepath:
            return

        try:
            text = self._extract_text(filepath)
            self.words = self._tokenize(text)

            if not self.words:
                self.status_label.config(text="No words found in file")
                return

            self.current_index = 0
            self._display_word(self.words[0])
            self._update_progress()

            self.play_btn.config(state=tk.NORMAL)
            self.reset_btn.config(state=tk.NORMAL)
            self.status_label.config(text=f"Loaded: {filepath.split('/')[-1]}")

        except Exception as e:
            self.status_label.config(text=f"Error: {str(e)}")

    def _load_text(self):
        """Load text from the text input widget."""
        text = self.text_input.get("1.0", tk.END).strip()

        if not text:
            self.status_label.config(text="No text to load - paste some text first")
            return

        try:
            self.words = self._tokenize(text)

            if not self.words:
                self.status_label.config(text="No words found in text")
                return

            self.current_index = 0
            self._display_word(self.words[0])
            self._update_progress()

            self.play_btn.config(state=tk.NORMAL)
            self.reset_btn.config(state=tk.NORMAL)
            self.status_label.config(text=f"Loaded {len(self.words)} words from text input")

        except Exception as e:
            self.status_label.config(text=f"Error: {str(e)}")

    def _extract_text(self, filepath: str) -> str:
        """Extract text from various file formats."""
        if filepath.lower().endswith('.pdf'):
            if not PDF_SUPPORT:
                raise ImportError("pypdf not installed. Run: pip install pypdf")
            reader = PdfReader(filepath)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + " "
            return text

        elif filepath.lower().endswith('.docx'):
            if not DOCX_SUPPORT:
                raise ImportError("python-docx not installed. Run: pip install python-docx")
            doc = Document(filepath)
            return " ".join([para.text for para in doc.paragraphs])

        else:
            with open(filepath, 'r', encoding='utf-8') as f:
                return f.read()

    @staticmethod
    def _tokenize(text: str) -> list:
        """Split text into words, preserving punctuation."""
        # Split on whitespace and filter empty strings
        words = text.split()
        return [w for w in words if w.strip()]

    def _toggle_play(self):
        """Toggle play/pause state."""
        if not self.words:
            return

        if self.is_playing:
            self._pause()
        else:
            self._play()

    def _play(self):
        """Start playing."""
        if self.current_index >= len(self.words):
            self.current_index = 0

        self.is_playing = True
        self.play_btn.config(text="Pause")
        self.status_label.config(text="Playing...")
        self.stop_event.clear()

        self.play_thread = threading.Thread(target=self._play_loop, daemon=True)
        self.play_thread.start()

    def _pause(self):
        """Pause playback."""
        self.is_playing = False
        self.stop_event.set()
        self.play_btn.config(text="Play")
        self.status_label.config(text="Paused")

    def _play_loop(self):
        """Main playback loop (runs in separate thread)."""
        while self.current_index < len(self.words) and not self.stop_event.is_set():
            word = self.words[self.current_index]

            # Update UI from main thread
            self.root.after(0, lambda w=word: self._display_word(w))
            self.root.after(0, self._update_progress)

            # Calculate delay
            base_delay = 60.0 / self.wpm.get()
            multiplier = self.get_delay_multiplier(word)
            delay = base_delay * multiplier

            # Wait (checking for stop event)
            if self.stop_event.wait(timeout=delay):
                break

            self.current_index += 1

        if self.current_index >= len(self.words):
            self.root.after(0, self._on_complete)

    def _on_complete(self):
        """Called when playback completes."""
        self.is_playing = False
        self.play_btn.config(text="Play")
        self.status_label.config(text="Complete! Press Play to restart.")

    def _reset(self):
        """Reset to beginning."""
        was_playing = self.is_playing
        if was_playing:
            self._pause()

        self.current_index = 0
        if self.words:
            self._display_word(self.words[0])
            self._update_progress()
        self.status_label.config(text="Reset to beginning")

    def _step(self, delta):
        """Step forward or backward by delta words."""
        if not self.words:
            return

        was_playing = self.is_playing
        if was_playing:
            self._pause()

        self.current_index = max(0, min(len(self.words) - 1, self.current_index + delta))
        self._display_word(self.words[self.current_index])
        self._update_progress()

    def _seek(self, event):
        """Seek to position based on click."""
        if not self.words:
            return

        was_playing = self.is_playing
        if was_playing:
            self._pause()

        width = self.progress_canvas.winfo_width()
        progress = event.x / width
        self.current_index = int(progress * len(self.words))
        self.current_index = max(0, min(len(self.words) - 1, self.current_index))

        self._display_word(self.words[self.current_index])
        self._update_progress()


def main():
    """Main entry point."""
    root = tk.Tk()
    app = SpeedReader(root)
    root.mainloop()


if __name__ == "__main__":
    main()
