from fastapi import FastAPI, File, UploadFile, Form, Request
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import os

# Import all your utility modules
from nutrition import get_nutrition_recommendations
from exercise import get_exercise_plan
from visualization import create_value_plot
from pdf_export import export_report_to_pdf
from disease_prediction import predict_diseases
from doctor_recommendation import recommend_doctors
from wellness import get_wellness_guidance
from image_analysis import analyze_blood_image
from notification import get_health_alerts
from dashboard import get_dashboard_stats
from chatbot import get_chatbot_response
from translator import translate_text

# Import PDF utilities (make sure pdf_utils.py is present and correct)
from pdf_utils import extract_text_from_any_pdf, parse_features_from_text


# Initialize app & static/template dirs
app = FastAPI(title="Blood Test Analyzer")
os.makedirs("data", exist_ok=True)
os.makedirs("outputs", exist_ok=True)
os.makedirs("static", exist_ok=True)
templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("upload.html", {"request": request})

@app.get("/upload", response_class=HTMLResponse)
async def upload_page(request: Request):
    return templates.TemplateResponse("upload.html", {"request": request})

@app.post("/analyze", response_class=HTMLResponse)
async def analyze_report(request: Request, file: UploadFile = File(...), query: str = Form(...)):
    temp_path = "temp_upload.pdf"
    with open(temp_path, 'wb') as f:
        f.write(file.file.read())

    poppler_path = r"C:\Users\udaya\Downloads\-Blood-Test-Report-Analyzer-main\poppler-25.11.0\Library\bin"
    pdf_text = extract_text_from_any_pdf(temp_path, poppler_path=poppler_path)
    print("---- RAW PDF TEXT ----")
    print(pdf_text)
    print("----------------------")
    features = parse_features_from_text(pdf_text)
    print("[DEBUG] Extracted features:", features)
    os.remove(temp_path)

    if not features:
        analysis = "Could not extract blood test values from your report. Please upload a clear PDF with relevant details."
        plot_img = None
        nutrition = []
        exercise = []
        error = analysis
    else:
        analysis = "AI Risk Assessment:\nExtracted Values:\n" + "\n".join([f"{k}: {v}" for k, v in features.items()])
        nutrition = get_nutrition_recommendations(features)
        exercise = get_exercise_plan(features)
        plot_img = create_value_plot(features)
        error = None

    print("[DEBUG] Final analysis for template:", analysis)

    request.app.state.features = features
    request.app.state.analysis = analysis
    request.app.state.file_name = file.filename
    request.app.state.query = query
    request.app.state.nutrition = nutrition
    request.app.state.exercise = exercise
    request.app.state.plot_img = plot_img

    return templates.TemplateResponse("result.html", {
        "request": request,
        "file_name": file.filename,
        "query": query,
        "analysis": analysis,
        "error": error,
        "nutrition": nutrition,
        "exercise": exercise,
        "plot_img": plot_img
    })


@app.get("/nutrition", response_class=HTMLResponse)
async def nutrition_page(request: Request):
    nutrition = getattr(request.app.state, "nutrition", [])
    return templates.TemplateResponse("nutrition.html", {"request": request, "nutrition": nutrition})

@app.get("/exercise", response_class=HTMLResponse)
async def exercise_page(request: Request):
    exercise = getattr(request.app.state, "exercise", [])
    return templates.TemplateResponse("exercise.html", {"request": request, "exercise": exercise})

@app.get("/visualization", response_class=HTMLResponse)
async def visualization_page(request: Request):
    plot_img = getattr(request.app.state, "plot_img", "/static/barplot.png")
    return templates.TemplateResponse("visualization.html", {"request": request, "plot_img": plot_img})

@app.get("/export_pdf", response_class=HTMLResponse)
async def export_pdf_page(request: Request):
    features = getattr(request.app.state, "features", {})
    file_name = getattr(request.app.state, "file_name", "report.pdf")
    pdf_path = f"outputs/{file_name.replace('.pdf','_export.pdf')}"
    if features:
        export_report_to_pdf(features, pdf_path)
        export_pdf_link = f"/download/{os.path.basename(pdf_path)}"
    else:
        export_pdf_link = "#"
    return templates.TemplateResponse("export.html", {
        "request": request,
        "export_pdf": export_pdf_link
    })


@app.get("/download/{pdf_name}")
async def download_report(pdf_name: str):
    file_path = f"outputs/{pdf_name}"
    return FileResponse(file_path, media_type='application/pdf', filename=pdf_name)

@app.get("/disease", response_class=HTMLResponse)
async def disease_page(request: Request):
    features = getattr(request.app.state, "features", {})
    try:
        if not features:
            disease_scores = []
            error = "No features found. Please upload a valid report and run analysis first."
        else:
            diseases, scores = predict_diseases(features)
            disease_scores = list(zip(diseases, scores))
            error = None
    except Exception as e:
        disease_scores = []
        error = f"Internal server error: {str(e)}"
    return templates.TemplateResponse("disease.html", {
        "request": request,
        "disease_scores": disease_scores,
        "error": error
    })

@app.get("/doctor", response_class=HTMLResponse)
async def doctor_page(request: Request):
    features = getattr(request.app.state, "features", {})
    try:
        if not features:
            doctors = []
            error = "No features found. Please upload a valid report and run analysis first."
        else:
            doctors = recommend_doctors(features)
            error = None
    except Exception as e:
        doctors = []
        error = f"Internal server error: {str(e)}"
    return templates.TemplateResponse("doctor.html", {
        "request": request,
        "doctors": doctors,
        "error": error
    })


@app.get("/wellness", response_class=HTMLResponse)
async def wellness_page(request: Request):
    features = getattr(request.app.state, "features", {})
    wellness = get_wellness_guidance(features)
    return templates.TemplateResponse("wellness.html", {"request": request, "wellness": wellness})

@app.post("/image_analysis", response_class=HTMLResponse)
async def image_analysis_page(request: Request, img: UploadFile = File(...)):
    result, img_url = analyze_blood_image(img)
    return templates.TemplateResponse("image_analysis.html", {"request": request, "result": result, "img_url": img_url})

@app.get("/notification", response_class=HTMLResponse)
async def notification_page(request: Request):
    features = getattr(request.app.state, "features", {})
    alerts = get_health_alerts(features)
    return templates.TemplateResponse("notification.html", {"request": request, "alerts": alerts})

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(request: Request):
    features = getattr(request.app.state, "features", {})
    stats = get_dashboard_stats(features)
    return templates.TemplateResponse("dashboard.html", {"request": request, "stats": stats})

@app.get("/chatbot", response_class=HTMLResponse)
async def chatbot_page_get(request: Request):
    return templates.TemplateResponse("chatbot.html", {"request": request, "prompt": "", "reply": ""})

@app.post("/chatbot", response_class=HTMLResponse)
async def chatbot_page_post(request: Request, prompt: str = Form(...)):
    reply = get_chatbot_response(prompt)
    return templates.TemplateResponse("chatbot.html", {"request": request, "prompt": prompt, "reply": reply})

@app.get("/translator", response_class=HTMLResponse)
async def translator_page_get(request: Request):
    return templates.TemplateResponse("translator.html", {"request": request, "output": ""})

@app.post("/translate", response_class=HTMLResponse)
async def translate_page_post(request: Request, text: str = Form(...), lang: str = Form(...)):
    output = translate_text(text, lang)
    return templates.TemplateResponse("translator.html", {"request": request, "output": output})

@app.get("/result", response_class=HTMLResponse)
async def result_page(request: Request):
    return templates.TemplateResponse("result.html", {
        "request": request,
        "file_name": getattr(request.app.state, "file_name", ""),
        "query": getattr(request.app.state, "query", ""),
        "analysis": getattr(request.app.state, "analysis", ""),
        "error": None
    })
