#!/usr/bin/env python3

"""
Development server with enhanced auto-reload functionality
Watches for changes in Python files, HTML templates, and other assets
"""

import os
import sys
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import subprocess
import time
import signal
import threading
from pathlib import Path

class ReloadHandler(FileSystemEventHandler):
    """Handle file system events and trigger reloads"""
    
    def __init__(self, server_process_holder):
        self.server_process = server_process_holder
        self.last_reload = 0
        self.reload_delay = 1  # Minimum seconds between reloads
        
    def should_reload(self, filepath):
        """Check if file change should trigger a reload"""
        # Watch these file types
        watch_extensions = {'.py', '.html', '.css', '.js', '.json'}
        
        # Skip these directories
        ignore_dirs = {'__pycache__', '.git', 'venv', '.vscode', 'node_modules'}
        
        path = Path(filepath)
        
        # Check if file is in ignored directory
        for part in path.parts:
            if part in ignore_dirs:
                return False
                
        # Check file extension
        if path.suffix.lower() in watch_extensions:
            return True
            
        return False
        
    def on_modified(self, event):
        """Handle file modification events"""
        if event.is_directory:
            return
            
        current_time = time.time()
        if current_time - self.last_reload < self.reload_delay:
            return
            
        if self.should_reload(event.src_path):
            self.last_reload = current_time
            print(f"\n🔄 File changed: {event.src_path}")
            print("♻️  Reloading server...")
            self.restart_server()
            
    def restart_server(self):
        """Restart the Flask server"""
        try:
            # Stop current server
            if self.server_process['process']:
                self.server_process['process'].terminate()
                self.server_process['process'].wait()
                
            # Start new server
            self.start_server()
            
        except Exception as e:
            print(f"❌ Error restarting server: {e}")
            
    def start_server(self):
        """Start the Flask server"""
        try:
            venv_python = "./venv/bin/python3"
            if not os.path.exists(venv_python):
                venv_python = "python3"
                
            self.server_process['process'] = subprocess.Popen(
                [venv_python, "app.py"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
                universal_newlines=True
            )
            
            # Start output monitoring in separate thread
            threading.Thread(
                target=self.monitor_server_output,
                daemon=True
            ).start()
            
            print("✅ Server restarted successfully")
            
        except Exception as e:
            print(f"❌ Error starting server: {e}")
            
    def monitor_server_output(self):
        """Monitor and display server output"""
        if not self.server_process['process']:
            return
            
        # Monitor stdout
        def read_stdout():
            try:
                for line in iter(self.server_process['process'].stdout.readline, ''):
                    if line:
                        print(f"[SERVER] {line.rstrip()}")
                        if "Running on" in line:
                            print("🚀 Server is ready!")
            except:
                pass
                
        # Monitor stderr  
        def read_stderr():
            try:
                for line in iter(self.server_process['process'].stderr.readline, ''):
                    if line:
                        print(f"[ERROR] {line.rstrip()}")
            except:
                pass
                
        threading.Thread(target=read_stdout, daemon=True).start()
        threading.Thread(target=read_stderr, daemon=True).start()

class DevServer:
    """Development server with file watching"""
    
    def __init__(self):
        self.server_process = {'process': None}
        self.observer = None
        self.handler = ReloadHandler(self.server_process)
        
    def start_watching(self):
        """Start file watching"""
        self.observer = Observer()
        
        # Watch current directory
        self.observer.schedule(self.handler, ".", recursive=True)
        
        self.observer.start()
        print("👀 Watching for file changes...")
        
    def start_server(self):
        """Start the initial server"""
        print("🚀 Starting Reversi Pro development server...")
        self.handler.start_server()
        
    def run(self):
        """Run the development server"""
        try:
            self.start_server()
            time.sleep(2)  # Give server time to start
            self.start_watching()
            
            print("\n" + "="*60)
            print("🎯 REVERSI PRO - DEVELOPMENT SERVER")
            print("="*60)
            print("🌐 URL: http://127.0.0.1:5001")
            print("👀 Auto-reload: ENABLED")
            print("📁 Watching: Python, HTML, CSS, JS, JSON files")
            print("🔥 Hot reload delay: 1 second")
            print("\n⌨️  Press Ctrl+C to stop")
            print("="*60 + "\n")
            
            # Keep running
            while True:
                time.sleep(1)
                
        except KeyboardInterrupt:
            self.shutdown()
            
        except Exception as e:
            print(f"❌ Development server error: {e}")
            self.shutdown()
            
    def shutdown(self):
        """Clean shutdown"""
        print("\n🛑 Shutting down development server...")
        
        if self.observer:
            self.observer.stop()
            self.observer.join()
            
        if self.server_process['process']:
            self.server_process['process'].terminate()
            self.server_process['process'].wait()
            
        print("✅ Development server stopped")

def main():
    """Main entry point"""
    # Change to script directory
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    # Check if we're in the right directory
    if not os.path.exists("app.py"):
        print("❌ app.py not found. Make sure you're in the project directory.")
        sys.exit(1)
        
    # Check for virtual environment
    if not os.path.exists("venv/bin/python3"):
        print("⚠️  Virtual environment not found at ./venv/")
        print("   Using system Python instead...")
        
    dev_server = DevServer()
    dev_server.run()

if __name__ == "__main__":
    main()