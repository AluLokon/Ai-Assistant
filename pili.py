import speech_recognition as sr
from openai import OpenAI
from openai import APIError, RateLimitError
import pyttsx3
import os
import webbrowser
import pyautogui
import keyboard
import time
import tkinter as tk
from PIL import Image, ImageTk
import threading
import subprocess

# ✅ Set your OpenAI API key here
client = OpenAI(api_key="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")

# 🎤 Setup text-to-speech
engine = pyttsx3.init()
def speak(text):
    print("Pili:", text)
    engine.say(text)
    engine.runAndWait()

# 🎧 Listen from mic
def listen():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        for attempt in range(3):  # Retry up to 3 times
            print(f"🎤 Pili is listening... (attempt {attempt+1}/3, speak now)")
            r.adjust_for_ambient_noise(source, duration=1)
            try:
                audio = r.listen(source, timeout=10, phrase_time_limit=10)  # Increased timeouts
                command = r.recognize_google(audio)
                print("You said:", command)
                return command.lower()
            except sr.WaitTimeoutError:
                speak("No voice detected. Trying again.")
                if attempt < 2:
                    continue
                else:
                    speak("No voice detected after 3 attempts. Switching to text input.")
                    return get_text_input()
            except sr.UnknownValueError:
                speak("Sorry, I couldn't understand. Trying again.")
                if attempt < 2:
                    continue
                else:
                    speak("Sorry, I couldn't understand after 3 attempts. Switching to text input.")
                    return get_text_input()
            except sr.RequestError:
                speak("Internet issue.")
                return ""
        return ""

# 📝 Fallback to text input
def get_text_input():
    speak("Please type your command.")
    try:
        command = input("Type your command: ").strip().lower()
        return command
    except KeyboardInterrupt:
        return ""

# 🤖 GPT call
def chat_with_gpt(prompt):
    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}]
        )
        return response.choices[0].message.content
    except RateLimitError as e:
        return "Sorry, I've exceeded my OpenAI quota. Please check your plan and billing details at https://platform.openai.com/account/billing."
    except APIError as e:
        return f"Error from OpenAI API: {str(e)}"
    except Exception as e:
        return f"Unexpected error: {str(e)}"

# 🧠 Execute commands
def execute_command(cmd):
    if "open" in cmd:
        # Extract the thing to open after "open"
        parts = cmd.split("open", 1)
        if len(parts) > 1:
            thing = parts[1].strip()
            if "google" in thing:
                if "search" in thing:
                    # Parse search query after "search"
                    search_parts = thing.split("search", 1)
                    if len(search_parts) > 1:
                        query = search_parts[1].strip()
                        url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
                        webbrowser.open(url)
                        speak(f"Searching Google for {query}.")
                    else:
                        webbrowser.open("https://www.google.com")
                        speak("Opening Google.")
                else:
                    webbrowser.open("https://www.google.com")
                    speak("Opening Google.")
            elif "notepad" in thing:
                if "write" in thing:
                    # Parse text to write after "write"
                    write_parts = thing.split("write", 1)
                    if len(write_parts) > 1:
                        text = write_parts[1].strip()
                        os.system("notepad")
                        time.sleep(2)  # Wait for Notepad to open
                        pyautogui.typewrite(text, interval=0.05)
                        speak(f"Writing '{text}' in Notepad.")
                    else:
                        os.system("notepad")
                        speak("Opening Notepad.")
                else:
                    os.system("notepad")
                    speak("Opening Notepad.")
            elif "chrome" in thing:
                os.system("start chrome")
                speak("Opening Chrome.")
            else:
                # Try to open as app or website
                if "." in thing:  # Assume it's a website if has dot
                    webbrowser.open("https://" + thing)
                    speak(f"Opening {thing}.")
                else:
                    # Check if it's a file on desktop
                    desktop_path = os.path.join(os.path.expanduser("~"), "Desktop", thing)
                    if os.path.exists(desktop_path):
                        try:
                            os.startfile(desktop_path)
                            speak(f"Opening {thing} from desktop.")
                        except Exception as e:
                            speak(f"Failed to open {thing}.")
                    else:
                        # Try to open directly
                        try:
                            os.startfile(thing)
                            speak(f"Opening {thing}.")
                        except FileNotFoundError:
                            speak(f"{thing} not found.")
                        except Exception as e:
                            speak(f"Failed to open {thing}.")
    elif "shutdown" in cmd:
        os.system("shutdown /s /t 1")
    elif "write a code" in cmd or "code" in cmd or "program" in cmd:
        code = chat_with_gpt(cmd)
        if code.startswith("Error from OpenAI") or code.startswith("Sorry, I've exceeded") or code.startswith("Unexpected error"):
            speak(code)
        else:
            speak("Generating code and opening Notepad to write it.")
            os.system("notepad")
            time.sleep(2)  # Wait for Notepad to open
            pyautogui.typewrite(code, interval=0.05)  # Type the code slowly
            speak("Code written in Notepad.")
    else:
        reply = chat_with_gpt(cmd)
        speak(reply)

# GUI Class for Pili Assistant
class PiliGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Pili Assistant")
        self.root.geometry("150x150")
        self.root.resizable(False, False)
        self.root.attributes("-topmost", True)  # Keep window on top
        self.root.overrideredirect(True)  # Remove window borders

        # Load and display circular logo
        try:
            image = Image.open("panther.png").convert("RGBA")
            image = image.resize((100, 100), Image.Resampling.LANCZOS)
            # Create circular mask
            mask = Image.new("L", (100, 100), 0)
            from PIL import ImageDraw
            draw = ImageDraw.Draw(mask)
            draw.ellipse((0, 0, 100, 100), fill=255)
            image.putalpha(mask)
            self.photo = ImageTk.PhotoImage(image)
            self.label = tk.Label(root, image=self.photo, bg="white")
            self.label.pack(expand=True)
            self.label.bind("<Button-1>", self.on_click)
        except Exception as e:
            print(f"Error loading image: {e}")
            self.label = tk.Label(root, text="Pili", font=("Arial", 20), bg="lightblue")
            self.label.pack(expand=True)
            self.label.bind("<Button-1>", self.on_click)

        self.listening = False
        self.listening_thread = None

    def on_click(self, event):
        if self.listening:
            # Stop listening
            self.listening = False
            if self.listening_thread and self.listening_thread.is_alive():
                self.listening_thread.join()
            speak("Listening stopped.")
        else:
            # Start listening
            self.listening = True
            self.listening_thread = threading.Thread(target=self.continuous_listen)
            self.listening_thread.daemon = True
            self.listening_thread.start()
            speak("Listening started.")

    def continuous_listen(self):
        while self.listening:
            command = listen()
            if "exit" in command or "stop" in command:
                speak("Goodbye!")
                self.root.quit()
                break
            elif command.strip() != "":
                execute_command(command)

# 🚀 Start Assistant
print("🔁 Pili is starting...")
speak("Hello, I am Pili, your assistant.")

# Start GUI
root = tk.Tk()
gui = PiliGUI(root)
root.mainloop()
