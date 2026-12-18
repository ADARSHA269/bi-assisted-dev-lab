# Python Code Explainer

A small, local web app that explains Python snippets line by line, summarizes their purpose, and highlights functions and variables. It uses Python's built-in syntax tree parser and simple rules; it does not run submitted code or send it to an AI service.

## Run it

1. Install Python 3.9 or newer.
2. Open a terminal in this folder:

   ```powershell
   cd day1\code-explainer
   ```

3. Start the server:

   ```powershell
   python app.py
   ```

4. Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser.

No packages or API key are needed. Stop the server with `Ctrl+C`.

## Run tests

From this folder, run:

```powershell
python -m unittest
```
