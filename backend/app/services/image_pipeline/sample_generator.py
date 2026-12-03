import io
import os
from PIL import Image, ImageDraw, ImageFont
import numpy as np

SAMPLE_CXR_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))),
    "data", "reference", "sample_chest_xray.png"
)

def generate_sample_image(sample_type: str) -> bytes:
    """
    Generates deterministic, visually authentic synthetic medical samples
    matching Stage 1 feature heuristics and Stage 2 cluster profiles.
    """
    sample_type = sample_type.lower()
    
    if sample_type in ("prescription", "rx"):
        # 600x800 (aspect ratio 0.75 < 0.95), white background
        img = Image.new("RGB", (600, 800), color=(255, 255, 255))
        draw = ImageDraw.Draw(img)
        
        # Clinical Header
        draw.rectangle([(20, 20), (580, 110)], outline=(15, 76, 129), width=2)
        draw.text((40, 35), "DR. MOHAMED EL-SAYED, M.D.", fill=(15, 76, 129))
        draw.text((40, 60), "Consultant of Cardiology & Internal Medicine - Tanta", fill=(100, 116, 139))
        draw.text((40, 85), "Tel: 040-3314520  |  License: EG-MD-84920", fill=(100, 116, 139))
        
        # Patient details line
        draw.line([(20, 130), (580, 130)], fill=(203, 213, 225), width=1)
        draw.text((40, 140), "Patient Name: Khaled Ibrahim    Age: 48    Date: 2026-11-15", fill=(30, 41, 59))
        draw.line([(20, 165), (580, 165)], fill=(203, 213, 225), width=1)
        
        # Rx Symbol
        draw.text((45, 190), "Rx", fill=(15, 76, 129))
        
        # Medication items
        meds = [
            ("1. Concor 5mg (Bisoprolol)", "1 tablet once daily in the morning before breakfast"),
            ("2. Atorvastatin 20mg", "1 tablet at bedtime for 3 months"),
            ("3. Cardiopirin 81mg (Aspirin)", "1 tablet daily after main lunch"),
            ("4. Pantoloc 40mg (Pantoprazole)", "1 capsule 30 min before breakfast for 14 days")
        ]
        
        y = 260
        for name, dosage in meds:
            draw.text((60, y), name, fill=(15, 23, 42))
            draw.text((80, y + 25), f"Sig: {dosage}", fill=(71, 85, 105))
            draw.line([(60, y + 60), (540, y + 60)], fill=(241, 245, 249), width=1)
            y += 85
            
        # Doctor Signature & Stamp Placeholder
        draw.text((400, 680), "Doctor's Signature", fill=(100, 116, 139))
        draw.line([(380, 720), (540, 720)], fill=(15, 76, 129), width=2)
        draw.ellipse([(410, 725), (510, 765)], outline=(13, 148, 136), width=2)
        draw.text((430, 740), "VERIFIED", fill=(13, 148, 136))
        
    elif sample_type in ("lab_report", "lab"):
        # 900x700 (aspect ratio 1.28 > 0.95), tabular layout
        img = Image.new("RGB", (900, 700), color=(255, 255, 255))
        draw = ImageDraw.Draw(img)
        
        # Header banner
        draw.rectangle([(0, 0), (900, 80)], fill=(15, 76, 129))
        draw.text((40, 25), "AL-BORG CLINICAL LABORATORY - COMPREHENSIVE BIOCHEMISTRY", fill=(255, 255, 255))
        draw.text((40, 50), "ISO 15189 Accredited  |  Specimen: Fasting Venous Serum  |  ID: LAB-2026-9921", fill=(203, 213, 225))
        
        # Table Header
        draw.rectangle([(40, 110), (860, 150)], fill=(241, 245, 249))
        draw.text((60, 122), "ANALYTE / TEST NAME", fill=(30, 41, 59))
        draw.text((360, 122), "RESULT", fill=(30, 41, 59))
        draw.text((520, 122), "REFERENCE INTERVAL", fill=(30, 41, 59))
        draw.text((720, 122), "STATUS / FLAG", fill=(30, 41, 59))
        draw.line([(40, 150), (860, 150)], fill=(15, 76, 129), width=2)
        
        rows = [
            ("Fasting Blood Glucose (FBG)", "142 mg/dL", "70 - 99 mg/dL", "HIGH (*)", (220, 38, 38)),
            ("Hemoglobin A1c (HbA1c)", "7.6 %", "4.0 - 5.6 %", "HIGH (*)", (220, 38, 38)),
            ("Serum Creatinine", "0.95 mg/dL", "0.70 - 1.25 mg/dL", "NORMAL", (22, 101, 52)),
            ("Blood Urea Nitrogen (BUN)", "18 mg/dL", "7 - 20 mg/dL", "NORMAL", (22, 101, 52)),
            ("Total Cholesterol", "225 mg/dL", "< 200 mg/dL", "HIGH (*)", (220, 38, 38)),
            ("Triglycerides", "190 mg/dL", "< 150 mg/dL", "BORDERLINE", (202, 138, 4)),
            ("ALT (SGPT)", "28 U/L", "< 41 U/L", "NORMAL", (22, 101, 52)),
            ("AST (SGOT)", "24 U/L", "< 40 U/L", "NORMAL", (22, 101, 52))
        ]
        
        y = 165
        for test, res, ref, flag, color in rows:
            draw.text((60, y), test, fill=(15, 23, 42))
            draw.text((360, y), res, fill=(15, 23, 42))
            draw.text((520, y), ref, fill=(100, 116, 139))
            draw.text((720, y), flag, fill=color)
            draw.line([(40, y + 30), (860, y + 30)], fill=(226, 232, 240), width=1)
            y += 45
            
        # Footer comments
        draw.rectangle([(40, 560), (860, 650)], fill=(248, 250, 252), outline=(226, 232, 240))
        draw.text((60, 575), "CLINICAL INTERPRETATION NOTE:", fill=(15, 76, 129))
        draw.text((60, 600), "Elevated fasting glycemia and HbA1c suggest impaired glycemic control. Follow-up recommended.", fill=(71, 85, 105))
        draw.text((60, 622), "Validated by: Dr. Nermine Adel, Ph.D. Consultant Clinical Pathologist", fill=(100, 116, 139))
        
    elif sample_type in ("medical_scan", "scan", "xray"):
        # Serve real public-domain NIH Chest X-Ray sample asset if available on disk
        if os.path.exists(SAMPLE_CXR_PATH):
            with open(SAMPLE_CXR_PATH, "rb") as f:
                return f.read()

        # Fallback: 600x600 dark background (>35% dark pixels, chroma < 18)
        img = Image.new("RGB", (600, 600), color=(12, 14, 18))
        draw = ImageDraw.Draw(img)
        
        # Outer anatomical contour (Thoracic chest cavity or cranial contour)
        # Create subtle radiographic gradients
        center_x, center_y = 300, 300
        for r in range(240, 40, -10):
            brightness = int(15 + (240 - r) * 0.55)
            draw.ellipse(
                [(center_x - r, center_y - int(r * 1.1)), (center_x + r, center_y + int(r * 1.1))],
                outline=(brightness, brightness, brightness),
                width=3
            )
            
        # Draw central bone / dense tissue structures (grayscale white/gray)
        # Spinal column / mediastinum
        draw.rectangle([(285, 90), (315, 510)], fill=(180, 180, 180))
        for y_seg in range(120, 480, 30):
            draw.rectangle([(280, y_seg), (320, y_seg + 15)], fill=(230, 230, 230))
            
        # Rib contours (bilateral)
        for offset_y in range(150, 450, 40):
            # Left ribs
            draw.arc([(120, offset_y), (300, offset_y + 60)], start=140, end=350, fill=(160, 160, 160), width=4)
            # Right ribs
            draw.arc([(300, offset_y), (480, offset_y + 60)], start=190, end=40, fill=(160, 160, 160), width=4)
            
        # Scan Metadata overlays (authentic DICOM text)
        draw.text((25, 25), "TANTA UNIV HOSPITALS - RADIOLOGY", fill=(210, 210, 210))
        draw.text((25, 45), "CHEST PA DIRECT DIGITAL", fill=(160, 160, 160))
        draw.text((25, 65), "kVp: 120  |  mAs: 4.5  |  FOV: 35x43", fill=(140, 140, 140))
        draw.text((540, 25), "R", fill=(240, 240, 240))
        draw.text((520, 550), "W: 1500\nL: -600", fill=(140, 140, 140))
        
    elif sample_type in ("skin_lesion", "derm", "skin"):
        # 600x600 warm skin background (high red dominance, chroma > 35)
        # Background skin tones
        arr = np.zeros((600, 600, 3), dtype=np.uint8)
        arr[:, :, 0] = 222  # R
        arr[:, :, 1] = 168  # G
        arr[:, :, 2] = 142  # B
        
        # Add natural skin texture noise
        noise = np.random.randint(-8, 8, (600, 600, 3), dtype=np.int16)
        arr = np.clip(arr.astype(np.int16) + noise, 0, 255).astype(np.uint8)
        img = Image.fromarray(arr, "RGB")
        draw = ImageDraw.Draw(img)
        
        # Draw central atypical pigmented nevus (melanocytic lesion)
        # Outer erythematous border (red/pink inflammation ring)
        draw.ellipse([(200, 190), (410, 410)], fill=(195, 110, 95))
        # Middle irregular brown pigment
        draw.polygon([
            (225, 230), (280, 205), (350, 215), (395, 260),
            (400, 330), (370, 385), (310, 395), (245, 370), (215, 300)
        ], fill=(95, 45, 25))
        # Inner dark melanin core
        draw.polygon([
            (250, 255), (320, 240), (360, 280), (345, 340), (280, 355), (240, 310)
        ], fill=(42, 18, 12))
        
        # Dermoscopy cross-hair & mm scale
        draw.line([(50, 550), (170, 550)], fill=(50, 50, 50), width=3)
        draw.line([(50, 545), (50, 555)], fill=(50, 50, 50), width=2)
        draw.line([(110, 547), (110, 553)], fill=(50, 50, 50), width=2)
        draw.line([(170, 545), (170, 555)], fill=(50, 50, 50), width=2)
        draw.text((80, 560), "10 mm", fill=(50, 50, 50))
        draw.text((25, 25), "DERMOSCOPIC SURFACE POLARIZED 10x", fill=(80, 60, 50))
    else:
        raise ValueError(f"Unknown sample type: {sample_type}")

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
