from fastapi import FastAPI, File, UploadFile, Form, Request
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import os

# Import your modules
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

from pdf_utils import extract_text_from_any_pdf, parse_features_from_text

app = FastAPI(title="Blood Test Analyzer")

# Create directories if missing
os.makedirs("data", exist_ok=True)
os.makedirs("outputs", exist_ok=True)
os.makedirs("static", exist_ok=True)

templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")


# ------------------------- HOME -------------------------
@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("upload.html", {"request": request})


@app.get("/upload", response_class=HTMLResponse)
async def upload_page(request: Request):
    return templates.TemplateResponse("upload.html", {"request": request})


# ------------------------- ANALYSIS -------------------------
@app.post("/analyze", response_class=HTMLResponse)
async def analyze_report(request: Request, file: UploadFile = File(...), query: str = Form("")):
    temp_path = "temp_upload.pdf"

    with open(temp_path, 'wb') as f:
        f.write(file.file.read())

    poppler_path = r"C:\Users\udaya\Documents\AI Driven Blood Report Analyzer\poppler-25.11.0\Library\bin"

    pdf_text = extract_text_from_any_pdf(temp_path, poppler_path=poppler_path)
    os.remove(temp_path)

    features = parse_features_from_text(pdf_text)

    if not features:
        analysis = "Could not extract blood test values. Upload a clear PDF."
        nutrition = []
        exercise = []
        plot_img = None
        error = analysis
    else:
        analysis = "AI Risk Assessment:\n" + "\n".join([f"{k}: {v}" for k, v in features.items()])
        nutrition = get_nutrition_recommendations(features)
        exercise = get_exercise_plan(features)
        plot_img = create_value_plot(features)
        error = None

    # Save to global app state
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


# ------------------------- NUTRITION -------------------------
@app.get("/nutrition", response_class=HTMLResponse)
async def nutrition_page(request: Request):
    return templates.TemplateResponse("nutrition.html", {
        "request": request,
        "nutrition": getattr(request.app.state, "nutrition", [])
    })


# ------------------------- EXERCISE -------------------------
@app.get("/exercise", response_class=HTMLResponse)
async def exercise_page(request: Request):
    return templates.TemplateResponse("exercise.html", {
        "request": request,
        "exercise": getattr(request.app.state, "exercise", [])
    })


# ------------------------- VISUALIZATION -------------------------
@app.get("/visualization", response_class=HTMLResponse)
async def visualization_page(request: Request):
    plot_img = getattr(request.app.state, "plot_img", "/static/barplot.png")
    return templates.TemplateResponse("visualization.html", {
        "request": request,
        "plot_img": plot_img
    })


# ------------------------- EXPORT PDF (FIXED) -------------------------
@app.get("/export_pdf", response_class=HTMLResponse)
async def export_pdf_page(request: Request):

    features = getattr(request.app.state, "features", {})
    file_name = getattr(request.app.state, "file_name", "report.pdf")

    if not features:
        return templates.TemplateResponse("export.html", {
            "request": request,
            "export_pdf": None
        })

    pdf_filename = file_name.replace(".pdf", "_export.pdf")
    pdf_output_path = f"outputs/{pdf_filename}"

    # GENERATE PDF FIRST
    export_report_to_pdf(features, pdf_output_path)

    # ONLY AFTER SUCCESS → return download link
    download_link = f"/download/{pdf_filename}"

    return templates.TemplateResponse("export.html", {
        "request": request,
        "export_pdf": download_link
    })


# ------------------------- DOWNLOAD PDF -------------------------
@app.get("/download/{pdf_name}")
async def download_report(pdf_name: str):
    file_path = f"outputs/{pdf_name}"

    if not os.path.exists(file_path):
        return {"error": "PDF not found."}

    return FileResponse(
        file_path,
        media_type="application/pdf",
        filename=pdf_name
    )


# ------------------------- DISEASE -------------------------
@app.get("/disease", response_class=HTMLResponse)
async def disease_page(request: Request):
    features = getattr(request.app.state, "features", {})

    if not features:
        return templates.TemplateResponse("disease.html", {
            "request": request,
            "disease_scores": [],
            "error": "No features found."
        })

    diseases, scores = predict_diseases(features)
    disease_scores = list(zip(diseases, scores))

    return templates.TemplateResponse("disease.html", {
        "request": request,
        "disease_scores": disease_scores,
        "error": None
    })


# ------------------------- DOCTOR -------------------------
@app.get("/doctor", response_class=HTMLResponse)
async def doctor_page(request: Request):
    features = getattr(request.app.state, "features", {})

    if not features:
        return templates.TemplateResponse("doctor.html", {
            "request": request,
            "doctors": [],
            "error": "Run analysis first."
        })

    doctors = recommend_doctors(features)

    return templates.TemplateResponse("doctor.html", {
        "request": request,
        "doctors": doctors,
        "error": None
    })


# ------------------------- WELLNESS -------------------------
@app.get("/wellness", response_class=HTMLResponse)
async def wellness_page(request: Request):
    features = getattr(request.app.state, "features", {})
    wellness = get_wellness_guidance(features)

    return templates.TemplateResponse("wellness.html", {
        "request": request,
        "wellness": wellness
    })


# ------------------------- IMAGE ANALYSIS -------------------------
@app.post("/image_analysis", response_class=HTMLResponse)
async def image_analysis_page(request: Request, img: UploadFile = File(...)):
    result, img_url = analyze_blood_image(img)

    return templates.TemplateResponse("image_analysis.html", {
        "request": request,
        "result": result,
        "img_url": img_url
    })


# ------------------------- NOTIFICATIONS -------------------------
@app.get("/notification", response_class=HTMLResponse)
async def notification_page(request: Request):
    alerts = get_health_alerts(getattr(request.app.state, "features", {}))

    return templates.TemplateResponse("notification.html", {
        "request": request,
        "alerts": alerts
    })


# ------------------------- DASHBOARD -------------------------
@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(request: Request):
    stats = get_dashboard_stats(getattr(request.app.state, "features", {}))

    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "stats": stats
    })


# ------------------------- RESULT PAGE -------------------------
@app.get("/result", response_class=HTMLResponse)
async def result_page(request: Request):
    return templates.TemplateResponse("result.html", {
        "request": request,
        "file_name": getattr(request.app.state, "file_name", ""),
        "query": getattr(request.app.state, "query", ""),
        "analysis": getattr(request.app.state, "analysis", ""),
        "error": None
    })
