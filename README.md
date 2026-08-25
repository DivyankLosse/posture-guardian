# Poise and Align

A split repository housing two related webcam-based tracking applications focused on practice and habit-building.

## The Apps

*   **Poise**: A desktop posture monitor that runs in the background. It watches for sustained poor posture (like leaning or slouching) while you work and alerts you to sit up straight, helping you build better posture habits.
*   **Align**: A privacy-first yoga companion. Align guides you through yoga sequences, providing real-time, on-device form feedback. It helps you practice consistently without focusing on metrics like calories or weight—just your form and your streak.

## Download

**Do not download the repository ZIP file** if you just want to use the applications.

Instead, visit the [Releases page](../../releases/latest) to download the latest Windows installers (`Poise-Setup.exe` and `Align-Setup.exe`).

## Privacy

**Your privacy is paramount.** Both Poise and Align run entirely on your local machine.
*   **No video is uploaded to the cloud.**
*   **No video is recorded or persisted on your hard drive.**
*   All pose extraction and posture analysis happens on-device in real time.

## Build from Source

If you want to modify the code or build the applications yourself, follow these steps:

1.  Clone this repository.
2.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```
3.  To build the executables and installers, you must have [Inno Setup 6](https://jrsoftware.org/isdl.php) installed on your system. Run:
    ```bash
    python packaging/build.py all
    ```

## Testing

To run the full test suite, use the following command:

```bash
pytest common/tests client/tests yoga/tests tests
```
