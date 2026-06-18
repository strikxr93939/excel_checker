"""
Flask веб-приложение для сверки Excel-файлов.
Запуск: python app.py
Открыть: http://localhost:5000
"""

import os
import sys
import uuid
import yaml
from pathlib import Path
from flask import Flask, render_template, request, jsonify

sys.path.insert(0, str(Path(__file__).parent))
from agents import parser, mapper, comparator, reporter

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = "uploads"
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB

ALLOWED_EXTENSIONS = {"xlsx", "xls"}


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def load_config():
    with open("config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


@app.route("/ollama-status")
def ollama_status():
    """Проверяет доступность Ollama и наличие нужной модели."""
    config = load_config()
    base_url = config["ollama"]["base_url"]
    model = config["ollama"]["model"]
    try:
        # Получаем список загруженных моделей
        resp = requests.get(f"{base_url}/api/tags", timeout=5)
        resp.raise_for_status()
        models = [m["name"] for m in resp.json().get("models", [])]
        model_ready = any(m == model or m.startswith(model.split(":")[0]) for m in models)
        return jsonify({
            "ok": model_ready,
            "model": model,
            "available_models": models,
            "message": f"Модель '{model}' готова" if model_ready else f"Модель '{model}' не найдена. Запусти: ollama pull {model}",
        })
    except Exception as e:
        return jsonify({
            "ok": False,
            "model": model,
            "available_models": [],
            "message": f"Ollama недоступна по адресу {base_url}. Запусти: ollama serve",
        })


@app.route("/")
def index():
    config = load_config()
    params = [p["name"] for p in config["parameters"]]
    return render_template("index.html", params=params)


@app.route("/config", methods=["GET"])
def get_config():
    config = load_config()
    return jsonify(config)


@app.route("/config", methods=["POST"])
def save_config():
    data = request.json
    config = load_config()
    config["parameters"] = data.get("parameters", config["parameters"])
    config["numeric_tolerance"] = data.get("numeric_tolerance", config["numeric_tolerance"])
    config["case_sensitive"] = data.get("case_sensitive", config["case_sensitive"])
    with open("config.yaml", "w", encoding="utf-8") as f:
        yaml.dump(config, f, allow_unicode=True, default_flow_style=False)
    return jsonify({"status": "ok"})


@app.route("/check", methods=["POST"])
def check():
    # Проверяем файлы
    if "checked" not in request.files or "reference" not in request.files:
        return jsonify({"error": "Нужно загрузить оба файла"}), 400

    checked_file = request.files["checked"]
    reference_file = request.files["reference"]

    if not checked_file.filename or not reference_file.filename:
        return jsonify({"error": "Файлы не выбраны"}), 400

    if not allowed_file(checked_file.filename) or not allowed_file(reference_file.filename):
        return jsonify({"error": "Поддерживаются только .xlsx и .xls файлы"}), 400

    # Сохраняем файлы во временные пути
    session_id = str(uuid.uuid4())[:8]
    checked_path = os.path.join(app.config["UPLOAD_FOLDER"], f"{session_id}_checked.xlsx")
    reference_path = os.path.join(app.config["UPLOAD_FOLDER"], f"{session_id}_reference.xlsx")

    checked_file.save(checked_path)
    reference_file.save(reference_path)

    try:
        config = load_config()

        # Пайплайн
        parsed_data = parser.run(checked_path, reference_path)
        mapping_data = mapper.run(parsed_data, config)
        errors = comparator.run(parsed_data, mapping_data, config)
        result = reporter.run(
            errors,
            checked_file.filename,
            reference_file.filename,
            output_dir="reports"
        )

        # Формируем ответ для фронта
        return jsonify({
            "status": "ok",
            "error_count": result["error_count"],
            "errors": errors,
            "mapping": mapping_data,
            "sheets": list(parsed_data["checked"].keys()),
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        # Удаляем временные файлы
        for path in [checked_path, reference_path]:
            if os.path.exists(path):
                os.remove(path)


if __name__ == "__main__":
    os.makedirs("uploads", exist_ok=True)
    os.makedirs("reports", exist_ok=True)
    print("Excel Checker запущен: http://localhost:5000")
    app.run(debug=True, port=5000)
