#!/usr/bin/env python3
"""
Speed Reader - RSVP (Rapid Serial Visual Presentation) Application
Implements the Optimal Recognition Point (ORP) algorithm for speed reading.

Features:
- Dark/Light theme toggle
- Focus mode (hides controls)
- WPM presets
- Reading statistics
- Font size adjustment
- URL import
- Comprehension quiz
"""

import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import re
import threading
import time
import random
import urllib.request
import html.parser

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


class HTMLTextExtractor(html.parser.HTMLParser):
    """Extract text from HTML content."""

    def __init__(self):
        super().__init__()
        self.text = []
        self.skip_tags = {'script', 'style', 'nav', 'header', 'footer', 'aside'}
        self.current_tag = None

    def handle_starttag(self, tag, attrs):
        self.current_tag = tag

    def handle_endtag(self, tag):
        if tag in ('p', 'div', 'br', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li'):
            self.text.append(' ')
        self.current_tag = None

    def handle_data(self, data):
        if self.current_tag not in self.skip_tags:
            self.text.append(data)

    def get_text(self):
        return ' '.join(self.text)


class SpeedReader:
    """Main Speed Reader application using Tkinter."""

    # Theme definitions
    THEMES = {
        'dark': {
            'bg': "#000000",
            'text': "#FFFFFF",
            'pivot': "#FF0000",
            'accent': "#333333",
            'btn_bg': "#E0E0E0",
            'btn_fg': "#1A1A1A",
            'btn_active': "#CCCCCC",
            'btn_disabled_fg': "#666666",
            'input_bg': "#1a1a1a",
            'dim': "#666666",
        },
        'light': {
            'bg': "#F5F5F5",
            'text': "#1A1A1A",
            'pivot': "#CC0000",
            'accent': "#E0E0E0",
            'btn_bg': "#333333",
            'btn_fg': "#FFFFFF",
            'btn_active': "#555555",
            'btn_disabled_fg': "#999999",
            'input_bg': "#FFFFFF",
            'dim': "#888888",
        }
    }

    WPM_PRESETS = [200, 300, 450, 600]

    def __init__(self, root):
        self.root = root
        self.root.title("Speed Reader - RSVP")
        self.root.geometry("950x700")
        self.root.minsize(750, 600)

        # State variables
        self.words = []
        self.original_text = ""
        self.current_index = 0
        self.is_playing = False
        self.wpm = tk.IntVar(value=300)
        self.font_size = tk.IntVar(value=48)
        self.show_stats = tk.BooleanVar(value=True)
        self.focus_mode = tk.BooleanVar(value=False)
        self.sentence_pause = tk.DoubleVar(value=1.5)  # 1.5x normal, 2.0x long
        self.current_theme = 'dark'
        self.play_thread = None
        self.stop_event = threading.Event()
        self.start_time = None
        self.words_read = 0

        # Quiz state
        self.quiz_questions = []

        # Apply initial theme
        self.colors = self.THEMES[self.current_theme]
        self.root.configure(bg=self.colors['bg'])

        self._setup_ui()
        self._bind_keys()
        self._apply_theme()

    def _setup_ui(self):
        """Set up the user interface."""
        # Main container
        self.main_frame = tk.Frame(self.root, bg=self.colors['bg'])
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        # Top controls frame
        self.controls_frame = tk.Frame(self.main_frame, bg=self.colors['bg'])
        self.controls_frame.pack(fill=tk.X, pady=(0, 15))

        # Row 1: Main buttons
        btn_row1 = tk.Frame(self.controls_frame, bg=self.colors['bg'])
        btn_row1.pack(fill=tk.X, pady=(0, 8))

        # Load file button
        self.load_btn = tk.Button(
            btn_row1, text="Load File", command=self._load_file,
            font=("Helvetica", 11, "bold"), padx=15, pady=6,
            relief=tk.RAISED, borderwidth=1, cursor="hand2"
        )
        self.load_btn.pack(side=tk.LEFT)

        # Load URL button
        self.url_btn = tk.Button(
            btn_row1, text="Load URL", command=self._load_url_dialog,
            font=("Helvetica", 11, "bold"), padx=15, pady=6,
            relief=tk.RAISED, borderwidth=1, cursor="hand2"
        )
        self.url_btn.pack(side=tk.LEFT, padx=(8, 0))

        # Play/Pause button
        self.play_btn = tk.Button(
            btn_row1, text="Play", command=self._toggle_play,
            font=("Helvetica", 11, "bold"), padx=15, pady=6,
            relief=tk.RAISED, borderwidth=1, cursor="hand2", state=tk.DISABLED
        )
        self.play_btn.pack(side=tk.LEFT, padx=(8, 0))

        # Reset button
        self.reset_btn = tk.Button(
            btn_row1, text="Reset", command=self._reset,
            font=("Helvetica", 11, "bold"), padx=15, pady=6,
            relief=tk.RAISED, borderwidth=1, cursor="hand2", state=tk.DISABLED
        )
        self.reset_btn.pack(side=tk.LEFT, padx=(8, 0))

        # Quiz button
        self.quiz_btn = tk.Button(
            btn_row1, text="Quiz", command=self._start_quiz,
            font=("Helvetica", 11, "bold"), padx=15, pady=6,
            relief=tk.RAISED, borderwidth=1, cursor="hand2", state=tk.DISABLED
        )
        self.quiz_btn.pack(side=tk.LEFT, padx=(8, 0))

        # Theme toggle button
        self.theme_btn = tk.Button(
            btn_row1, text="Light", command=self._toggle_theme,
            font=("Helvetica", 10), padx=10, pady=6,
            relief=tk.RAISED, borderwidth=1, cursor="hand2"
        )
        self.theme_btn.pack(side=tk.RIGHT)

        # Focus mode toggle
        self.focus_btn = tk.Button(
            btn_row1, text="Focus", command=self._toggle_focus_mode,
            font=("Helvetica", 10), padx=10, pady=6,
            relief=tk.RAISED, borderwidth=1, cursor="hand2"
        )
        self.focus_btn.pack(side=tk.RIGHT, padx=(0, 8))

        # Row 2: WPM controls
        self.wpm_frame = tk.Frame(self.controls_frame, bg=self.colors['bg'])
        self.wpm_frame.pack(fill=tk.X, pady=(0, 8))

        # WPM presets
        preset_label = tk.Label(
            self.wpm_frame, text="WPM:", font=("Helvetica", 10),
            bg=self.colors['bg'], fg=self.colors['dim']
        )
        preset_label.pack(side=tk.LEFT)

        self.preset_btns = []
        for wpm in self.WPM_PRESETS:
            btn = tk.Button(
                self.wpm_frame, text=str(wpm), command=lambda w=wpm: self._set_wpm(w),
                font=("Helvetica", 10), padx=8, pady=2,
                relief=tk.RAISED, borderwidth=1, cursor="hand2"
            )
            btn.pack(side=tk.LEFT, padx=(5, 0))
            self.preset_btns.append(btn)

        # WPM slider
        self.wpm_slider = ttk.Scale(
            self.wpm_frame, from_=60, to=1000, orient=tk.HORIZONTAL,
            variable=self.wpm, command=self._update_wpm_label, length=150
        )
        self.wpm_slider.pack(side=tk.LEFT, padx=(15, 5))

        self.wpm_label = tk.Label(
            self.wpm_frame, text="300 WPM", font=("Helvetica", 10),
            bg=self.colors['bg'], fg=self.colors['text'], width=10
        )
        self.wpm_label.pack(side=tk.LEFT)

        # Font size control
        font_label = tk.Label(
            self.wpm_frame, text="Size:", font=("Helvetica", 10),
            bg=self.colors['bg'], fg=self.colors['dim']
        )
        font_label.pack(side=tk.RIGHT)

        self.font_slider = ttk.Scale(
            self.wpm_frame, from_=24, to=72, orient=tk.HORIZONTAL,
            variable=self.font_size, command=self._update_font_size, length=100
        )
        self.font_slider.pack(side=tk.RIGHT, padx=(0, 5))

        # Row 3: Options
        self.options_frame = tk.Frame(self.controls_frame, bg=self.colors['bg'])
        self.options_frame.pack(fill=tk.X)

        self.stats_check = tk.Checkbutton(
            self.options_frame, text="Show Statistics", variable=self.show_stats,
            command=self._toggle_stats, font=("Helvetica", 10),
            bg=self.colors['bg'], fg=self.colors['dim'],
            selectcolor=self.colors['accent'], activebackground=self.colors['bg']
        )
        self.stats_check.pack(side=tk.LEFT)

        # Sentence pause toggle
        pause_label = tk.Label(
            self.options_frame, text="Sentence Pause:", font=("Helvetica", 10),
            bg=self.colors['bg'], fg=self.colors['dim']
        )
        pause_label.pack(side=tk.LEFT, padx=(20, 5))

        self.pause_normal_btn = tk.Button(
            self.options_frame, text="Normal", command=lambda: self._set_pause(1.5),
            font=("Helvetica", 9), padx=8, pady=2,
            relief=tk.SUNKEN, borderwidth=1, cursor="hand2"
        )
        self.pause_normal_btn.pack(side=tk.LEFT, padx=(0, 3))

        self.pause_long_btn = tk.Button(
            self.options_frame, text="Long", command=lambda: self._set_pause(2.0),
            font=("Helvetica", 9), padx=8, pady=2,
            relief=tk.RAISED, borderwidth=1, cursor="hand2"
        )
        self.pause_long_btn.pack(side=tk.LEFT)

        # Word display area
        self.display_frame = tk.Frame(self.main_frame, bg=self.colors['bg'])
        self.display_frame.pack(fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(
            self.display_frame, bg=self.colors['bg'], highlightthickness=0
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # Font for word display
        self.word_font = ("Courier New", self.font_size.get(), "bold")

        # Create canvas text items
        self.left_text = self.canvas.create_text(0, 0, text="", fill=self.colors['text'],
                                                  font=self.word_font, anchor=tk.E)
        self.pivot_text = self.canvas.create_text(0, 0, text="", fill=self.colors['pivot'],
                                                   font=self.word_font, anchor=tk.CENTER)
        self.right_text = self.canvas.create_text(0, 0, text="", fill=self.colors['text'],
                                                   font=self.word_font, anchor=tk.W)

        self.canvas.bind("<Configure>", self._draw_guide)

        # Statistics display
        self.stats_frame = tk.Frame(self.main_frame, bg=self.colors['bg'])
        self.stats_frame.pack(fill=tk.X, pady=(10, 0))

        self.stats_label = tk.Label(
            self.stats_frame, text="", font=("Helvetica", 10),
            bg=self.colors['bg'], fg=self.colors['dim']
        )
        self.stats_label.pack(side=tk.LEFT)

        self.time_label = tk.Label(
            self.stats_frame, text="", font=("Helvetica", 10),
            bg=self.colors['bg'], fg=self.colors['dim']
        )
        self.time_label.pack(side=tk.RIGHT)

        # Progress bar
        self.progress_frame = tk.Frame(self.main_frame, bg=self.colors['bg'])
        self.progress_frame.pack(fill=tk.X, pady=(10, 0))

        self.progress_canvas = tk.Canvas(
            self.progress_frame, height=20, bg=self.colors['accent'],
            highlightthickness=0, cursor="hand2"
        )
        self.progress_canvas.pack(fill=tk.X)
        self.progress_canvas.bind("<Button-1>", self._seek)
        self.progress_canvas.bind("<B1-Motion>", self._seek)

        self.progress_rect = self.progress_canvas.create_rectangle(
            0, 0, 0, 20, fill=self.colors['pivot'], outline=""
        )

        # Status bar
        self.status_frame = tk.Frame(self.main_frame, bg=self.colors['bg'])
        self.status_frame.pack(fill=tk.X, pady=(8, 0))

        self.status_label = tk.Label(
            self.status_frame, text="Load a file or URL to begin",
            bg=self.colors['bg'], fg=self.colors['dim'], font=("Helvetica", 10)
        )
        self.status_label.pack(side=tk.LEFT)

        self.word_count_label = tk.Label(
            self.status_frame, text="", bg=self.colors['bg'],
            fg=self.colors['dim'], font=("Helvetica", 10)
        )
        self.word_count_label.pack(side=tk.RIGHT)

        # Text input area
        self.input_frame = tk.Frame(self.main_frame, bg=self.colors['bg'])
        self.input_frame.pack(fill=tk.X, pady=(12, 0))

        text_label = tk.Label(
            self.input_frame, text="Or paste text here:",
            bg=self.colors['bg'], fg=self.colors['dim'], font=("Helvetica", 10)
        )
        text_label.pack(anchor=tk.W)

        text_container = tk.Frame(self.input_frame, bg=self.colors['bg'])
        text_container.pack(fill=tk.X, pady=(5, 0))

        self.text_input = tk.Text(
            text_container, height=3, bg=self.colors['input_bg'],
            fg=self.colors['text'], insertbackground=self.colors['text'],
            font=("Helvetica", 11), wrap=tk.WORD, relief=tk.FLAT, padx=10, pady=8
        )
        self.text_input.pack(side=tk.LEFT, fill=tk.X, expand=True)

        scrollbar = tk.Scrollbar(text_container, command=self.text_input.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.text_input.config(yscrollcommand=scrollbar.set)

        self.load_text_btn = tk.Button(
            self.input_frame, text="Load Text", command=self._load_text,
            font=("Helvetica", 11, "bold"), padx=15, pady=5,
            relief=tk.RAISED, borderwidth=1, cursor="hand2"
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
        self.root.bind("<f>", lambda e: self._toggle_focus_mode())
        self.root.bind("<Escape>", lambda e: self._exit_focus_mode())

    def _apply_theme(self):
        """Apply current theme to all widgets."""
        c = self.colors

        self.root.configure(bg=c['bg'])
        self.main_frame.configure(bg=c['bg'])

        # Update all frames
        for frame in [self.controls_frame, self.wpm_frame, self.options_frame,
                      self.display_frame, self.stats_frame, self.progress_frame,
                      self.status_frame, self.input_frame]:
            frame.configure(bg=c['bg'])

        # Update buttons
        for btn in [self.load_btn, self.url_btn, self.play_btn, self.reset_btn,
                    self.quiz_btn, self.load_text_btn]:
            btn.configure(bg=c['btn_bg'], fg=c['btn_fg'],
                         activebackground=c['btn_active'], activeforeground=c['btn_fg'],
                         disabledforeground=c['btn_disabled_fg'])

        for btn in self.preset_btns:
            btn.configure(bg=c['btn_bg'], fg=c['btn_fg'],
                         activebackground=c['btn_active'], activeforeground=c['btn_fg'])

        self.theme_btn.configure(bg=c['btn_bg'], fg=c['btn_fg'],
                                activebackground=c['btn_active'])
        self.focus_btn.configure(bg=c['btn_bg'], fg=c['btn_fg'],
                                activebackground=c['btn_active'])
        self.pause_normal_btn.configure(bg=c['btn_bg'], fg=c['btn_fg'],
                                       activebackground=c['btn_active'])
        self.pause_long_btn.configure(bg=c['btn_bg'], fg=c['btn_fg'],
                                     activebackground=c['btn_active'])

        # Update labels
        self.wpm_label.configure(bg=c['bg'], fg=c['text'])
        self.stats_label.configure(bg=c['bg'], fg=c['dim'])
        self.time_label.configure(bg=c['bg'], fg=c['dim'])
        self.status_label.configure(bg=c['bg'], fg=c['dim'])
        self.word_count_label.configure(bg=c['bg'], fg=c['dim'])

        # Update canvas
        self.canvas.configure(bg=c['bg'])
        self.canvas.itemconfig(self.left_text, fill=c['text'])
        self.canvas.itemconfig(self.pivot_text, fill=c['pivot'])
        self.canvas.itemconfig(self.right_text, fill=c['text'])

        # Update progress bar
        self.progress_canvas.configure(bg=c['accent'])
        self.progress_canvas.itemconfig(self.progress_rect, fill=c['pivot'])

        # Update text input
        self.text_input.configure(bg=c['input_bg'], fg=c['text'],
                                  insertbackground=c['text'])

        # Update checkbutton
        self.stats_check.configure(bg=c['bg'], fg=c['dim'],
                                   selectcolor=c['accent'], activebackground=c['bg'])

        # Redraw guides
        self._draw_guide()

    def _toggle_theme(self):
        """Toggle between dark and light themes."""
        self.current_theme = 'light' if self.current_theme == 'dark' else 'dark'
        self.colors = self.THEMES[self.current_theme]
        self.theme_btn.configure(text='Dark' if self.current_theme == 'light' else 'Light')
        self._apply_theme()

    def _toggle_focus_mode(self):
        """Toggle focus mode."""
        self.focus_mode.set(not self.focus_mode.get())
        self._update_focus_mode()

    def _exit_focus_mode(self):
        """Exit focus mode."""
        if self.focus_mode.get():
            self.focus_mode.set(False)
            self._update_focus_mode()

    def _update_focus_mode(self):
        """Update UI based on focus mode state."""
        if self.focus_mode.get():
            # Hide controls
            self.controls_frame.pack_forget()
            self.stats_frame.pack_forget()
            self.status_frame.pack_forget()
            self.input_frame.pack_forget()
            self.focus_btn.configure(relief=tk.SUNKEN)
        else:
            # Show controls
            self.controls_frame.pack(fill=tk.X, pady=(0, 15), before=self.display_frame)
            self.stats_frame.pack(fill=tk.X, pady=(10, 0), after=self.display_frame)
            self.progress_frame.pack(fill=tk.X, pady=(10, 0), after=self.stats_frame)
            self.status_frame.pack(fill=tk.X, pady=(8, 0), after=self.progress_frame)
            self.input_frame.pack(fill=tk.X, pady=(12, 0), after=self.status_frame)
            self.focus_btn.configure(relief=tk.RAISED)

    def _toggle_stats(self):
        """Toggle statistics display."""
        if self.show_stats.get():
            self.stats_frame.pack(fill=tk.X, pady=(10, 0), after=self.display_frame)
        else:
            self.stats_frame.pack_forget()

    def _set_wpm(self, wpm):
        """Set WPM to preset value."""
        self.wpm.set(wpm)
        self._update_wpm_label()

    def _update_wpm_label(self, value=None):
        """Update the WPM label."""
        self.wpm_label.config(text=f"{int(float(self.wpm.get()))} WPM")

    def _adjust_wpm(self, delta):
        """Adjust WPM by delta."""
        new_wpm = max(60, min(1000, self.wpm.get() + delta))
        self.wpm.set(new_wpm)
        self._update_wpm_label()

    def _update_font_size(self, value=None):
        """Update font size."""
        size = int(float(self.font_size.get()))
        self.word_font = ("Courier New", size, "bold")
        self.canvas.itemconfig(self.left_text, font=self.word_font)
        self.canvas.itemconfig(self.pivot_text, font=self.word_font)
        self.canvas.itemconfig(self.right_text, font=self.word_font)
        self._draw_guide()

    def _draw_guide(self, event=None):
        """Draw the center guide line and position text items."""
        self.canvas.delete("guide")
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()
        center_x = width // 2
        center_y = height // 2

        # Draw guide lines
        self.canvas.create_line(center_x, 0, center_x, 25,
                               fill=self.colors['pivot'], width=2, tags="guide")
        self.canvas.create_line(center_x, height - 25, center_x, height,
                               fill=self.colors['pivot'], width=2, tags="guide")

        # Calculate character width
        temp = self.canvas.create_text(0, 0, text="M", font=self.word_font)
        bbox = self.canvas.bbox(temp)
        self.canvas.delete(temp)
        char_width = bbox[2] - bbox[0] if bbox else 30
        half_char = char_width // 2

        # Position text items
        self.canvas.coords(self.left_text, center_x - half_char, center_y)
        self.canvas.coords(self.pivot_text, center_x, center_y)
        self.canvas.coords(self.right_text, center_x + half_char, center_y)

    @staticmethod
    def get_pivot_index(word: str) -> int:
        """Calculate the Optimal Recognition Point (ORP) index."""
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

    def get_delay_multiplier(self, word: str) -> float:
        """Calculate delay multiplier based on word characteristics."""
        multiplier = 1.0
        if word and word[-1] in '.!?;':
            multiplier *= self.sentence_pause.get()
        clean_word = re.sub(r'[^\w]', '', word)
        if len(clean_word) > 10:
            multiplier *= 1.2
        return multiplier

    def _set_pause(self, value: float):
        """Set sentence pause multiplier."""
        self.sentence_pause.set(value)
        # Update button appearances
        if value == 1.5:
            self.pause_normal_btn.config(relief=tk.SUNKEN)
            self.pause_long_btn.config(relief=tk.RAISED)
        else:
            self.pause_normal_btn.config(relief=tk.RAISED)
            self.pause_long_btn.config(relief=tk.SUNKEN)

    def _display_word(self, word: str):
        """Display a word with the pivot letter highlighted."""
        if not word:
            self.canvas.itemconfig(self.left_text, text="")
            self.canvas.itemconfig(self.pivot_text, text="")
            self.canvas.itemconfig(self.right_text, text="")
            return

        pivot_idx = min(self.get_pivot_index(word), len(word) - 1)
        left_part = word[:pivot_idx]
        pivot_char = word[pivot_idx]
        right_part = word[pivot_idx + 1:]

        self.canvas.itemconfig(self.left_text, text=left_part)
        self.canvas.itemconfig(self.pivot_text, text=pivot_char)
        self.canvas.itemconfig(self.right_text, text=right_part)

    def _update_progress(self):
        """Update the progress bar and statistics."""
        if not self.words:
            return

        progress = self.current_index / len(self.words)
        width = self.progress_canvas.winfo_width()
        self.progress_canvas.coords(self.progress_rect, 0, 0, width * progress, 20)
        self.word_count_label.config(text=f"{self.current_index + 1} / {len(self.words)}")

        # Update statistics
        if self.show_stats.get() and self.start_time:
            elapsed = time.time() - self.start_time
            words_remaining = len(self.words) - self.current_index
            current_wpm = self.wpm.get()
            time_remaining = (words_remaining / current_wpm) * 60

            mins_remaining = int(time_remaining // 60)
            secs_remaining = int(time_remaining % 60)

            self.stats_label.config(text=f"Words read: {self.current_index}")
            self.time_label.config(text=f"Time remaining: {mins_remaining}:{secs_remaining:02d}")

    def _load_file(self):
        """Load a text file."""
        filetypes = [("Text files", "*.txt")]
        if PDF_SUPPORT:
            filetypes.append(("PDF files", "*.pdf"))
        if DOCX_SUPPORT:
            filetypes.append(("Word documents", "*.docx"))
        filetypes.append(("All files", "*.*"))

        filepath = filedialog.askopenfilename(title="Select a file", filetypes=filetypes)
        if not filepath:
            return

        try:
            text = self._extract_text(filepath)
            self._load_content(text, filepath.split('/')[-1])
        except Exception as e:
            self.status_label.config(text=f"Error: {str(e)}")

    def _load_url_dialog(self):
        """Show dialog to load URL."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Load URL")
        dialog.geometry("500x120")
        dialog.configure(bg=self.colors['bg'])
        dialog.transient(self.root)
        dialog.grab_set()

        tk.Label(dialog, text="Enter URL:", bg=self.colors['bg'],
                fg=self.colors['text'], font=("Helvetica", 11)).pack(pady=(15, 5))

        url_entry = tk.Entry(dialog, width=60, font=("Helvetica", 11),
                            bg=self.colors['input_bg'], fg=self.colors['text'],
                            insertbackground=self.colors['text'])
        url_entry.pack(padx=20)
        url_entry.focus()

        def load():
            url = url_entry.get().strip()
            if url:
                dialog.destroy()
                self._load_url(url)

        tk.Button(dialog, text="Load", command=load,
                 bg=self.colors['btn_bg'], fg=self.colors['btn_fg'],
                 font=("Helvetica", 11, "bold"), padx=20, pady=5).pack(pady=15)

        dialog.bind("<Return>", lambda e: load())

    def _load_url(self, url):
        """Load content from URL."""
        try:
            self.status_label.config(text=f"Loading URL...")
            self.root.update()

            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url

            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=10) as response:
                html_content = response.read().decode('utf-8', errors='ignore')

            parser = HTMLTextExtractor()
            parser.feed(html_content)
            text = parser.get_text()

            # Clean up text
            text = re.sub(r'\s+', ' ', text).strip()

            if len(text) < 50:
                raise ValueError("Could not extract meaningful text from URL")

            self._load_content(text, url[:50] + "...")
        except Exception as e:
            self.status_label.config(text=f"Error loading URL: {str(e)}")

    def _load_text(self):
        """Load text from the text input widget."""
        text = self.text_input.get("1.0", tk.END).strip()
        if not text:
            self.status_label.config(text="No text to load")
            return
        self._load_content(text, "Text input")

    def _load_content(self, text, source):
        """Load content into the reader."""
        self.original_text = text
        self.words = self._tokenize(text)

        if not self.words:
            self.status_label.config(text="No words found")
            return

        self.current_index = 0
        self.words_read = 0
        self.start_time = None
        self._display_word(self.words[0])
        self._update_progress()

        self.play_btn.config(state=tk.NORMAL)
        self.reset_btn.config(state=tk.NORMAL)
        self.quiz_btn.config(state=tk.NORMAL)
        self.status_label.config(text=f"Loaded: {source}")

        # Generate quiz questions
        self._generate_quiz_questions()

    def _extract_text(self, filepath: str) -> str:
        """Extract text from various file formats."""
        if filepath.lower().endswith('.pdf'):
            if not PDF_SUPPORT:
                raise ImportError("pypdf not installed")
            reader = PdfReader(filepath)
            return " ".join(page.extract_text() for page in reader.pages)
        elif filepath.lower().endswith('.docx'):
            if not DOCX_SUPPORT:
                raise ImportError("python-docx not installed")
            doc = Document(filepath)
            return " ".join(para.text for para in doc.paragraphs)
        else:
            with open(filepath, 'r', encoding='utf-8') as f:
                return f.read()

    @staticmethod
    def _tokenize(text: str) -> list:
        """Split text into words."""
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

        if self.start_time is None:
            self.start_time = time.time()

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
        """Main playback loop."""
        while self.current_index < len(self.words) and not self.stop_event.is_set():
            word = self.words[self.current_index]
            self.root.after(0, lambda w=word: self._display_word(w))
            self.root.after(0, self._update_progress)

            base_delay = 60.0 / self.wpm.get()
            delay = base_delay * self.get_delay_multiplier(word)

            if self.stop_event.wait(timeout=delay):
                break

            self.current_index += 1
            self.words_read += 1

        if self.current_index >= len(self.words):
            self.root.after(0, self._on_complete)

    def _on_complete(self):
        """Called when playback completes."""
        self.is_playing = False
        self.play_btn.config(text="Play")
        self.status_label.config(text="Complete! Try the Quiz to test comprehension.")

    def _reset(self):
        """Reset to beginning."""
        if self.is_playing:
            self._pause()
        self.current_index = 0
        self.start_time = None
        self.words_read = 0
        if self.words:
            self._display_word(self.words[0])
            self._update_progress()
        self.status_label.config(text="Reset to beginning")

    def _step(self, delta):
        """Step forward or backward."""
        if not self.words:
            return
        if self.is_playing:
            self._pause()
        self.current_index = max(0, min(len(self.words) - 1, self.current_index + delta))
        self._display_word(self.words[self.current_index])
        self._update_progress()

    def _seek(self, event):
        """Seek to position based on click."""
        if not self.words:
            return
        if self.is_playing:
            self._pause()
        width = self.progress_canvas.winfo_width()
        progress = event.x / width
        self.current_index = max(0, min(len(self.words) - 1, int(progress * len(self.words))))
        self._display_word(self.words[self.current_index])
        self._update_progress()

    def _generate_quiz_questions(self):
        """Generate comprehension questions from the text."""
        self.quiz_questions = []

        # Extract sentences
        sentences = re.split(r'[.!?]+', self.original_text)
        sentences = [s.strip() for s in sentences if len(s.strip()) > 20]

        if len(sentences) < 3:
            return

        # Generate fill-in-the-blank questions
        random.shuffle(sentences)
        for sentence in sentences[:5]:
            words = sentence.split()
            if len(words) < 5:
                continue

            # Pick a content word to blank out
            content_words = [(i, w) for i, w in enumerate(words)
                           if len(w) > 4 and w.isalpha()]
            if not content_words:
                continue

            idx, answer = random.choice(content_words)
            blanked = words.copy()
            blanked[idx] = "_____"
            question = " ".join(blanked)

            # Generate wrong answers
            other_words = [w for w in self.words if w.isalpha() and
                          len(w) > 3 and w.lower() != answer.lower()]
            wrong = random.sample(other_words, min(3, len(other_words))) if other_words else []

            self.quiz_questions.append({
                'question': question,
                'answer': answer,
                'options': wrong + [answer]
            })

    def _start_quiz(self):
        """Start the comprehension quiz."""
        if not self.quiz_questions:
            messagebox.showinfo("Quiz", "Not enough content to generate questions.")
            return

        self._pause()

        quiz_window = tk.Toplevel(self.root)
        quiz_window.title("Comprehension Quiz")
        quiz_window.geometry("600x400")
        quiz_window.configure(bg=self.colors['bg'])
        quiz_window.transient(self.root)
        quiz_window.grab_set()

        score = [0]
        current_q = [0]
        questions = self.quiz_questions[:5]

        def show_question():
            for widget in quiz_window.winfo_children():
                widget.destroy()

            if current_q[0] >= len(questions):
                # Show results
                tk.Label(quiz_window, text="Quiz Complete!",
                        font=("Helvetica", 18, "bold"),
                        bg=self.colors['bg'], fg=self.colors['text']).pack(pady=30)
                tk.Label(quiz_window, text=f"Score: {score[0]} / {len(questions)}",
                        font=("Helvetica", 14),
                        bg=self.colors['bg'], fg=self.colors['text']).pack(pady=10)

                percentage = (score[0] / len(questions)) * 100
                if percentage >= 80:
                    feedback = "Excellent comprehension!"
                elif percentage >= 60:
                    feedback = "Good understanding. Try slowing down a bit."
                else:
                    feedback = "Consider reducing speed for better retention."

                tk.Label(quiz_window, text=feedback, font=("Helvetica", 12),
                        bg=self.colors['bg'], fg=self.colors['dim']).pack(pady=20)

                tk.Button(quiz_window, text="Close", command=quiz_window.destroy,
                         bg=self.colors['btn_bg'], fg=self.colors['btn_fg'],
                         font=("Helvetica", 11, "bold"), padx=20, pady=5).pack(pady=20)
                return

            q = questions[current_q[0]]

            tk.Label(quiz_window, text=f"Question {current_q[0] + 1} of {len(questions)}",
                    font=("Helvetica", 10), bg=self.colors['bg'],
                    fg=self.colors['dim']).pack(pady=(20, 10))

            tk.Label(quiz_window, text="Fill in the blank:",
                    font=("Helvetica", 12), bg=self.colors['bg'],
                    fg=self.colors['text']).pack(pady=5)

            tk.Label(quiz_window, text=q['question'], font=("Helvetica", 11),
                    bg=self.colors['bg'], fg=self.colors['text'],
                    wraplength=550).pack(pady=15, padx=20)

            options = q['options'].copy()
            random.shuffle(options)

            def check_answer(selected):
                if selected.lower() == q['answer'].lower():
                    score[0] += 1
                current_q[0] += 1
                show_question()

            for opt in options:
                tk.Button(quiz_window, text=opt, command=lambda o=opt: check_answer(o),
                         bg=self.colors['btn_bg'], fg=self.colors['btn_fg'],
                         font=("Helvetica", 11), padx=15, pady=5, width=20).pack(pady=5)

        show_question()


def main():
    """Main entry point."""
    root = tk.Tk()
    app = SpeedReader(root)
    root.mainloop()


if __name__ == "__main__":
    main()
