"""QR code generation helpers shared by the patient views."""

import base64
from io import BytesIO

import qrcode
from django.urls import reverse


def build_qr_context(request, health_record):
    """Return the template context for a patient's QR code (image + scan URL)."""
    scan_url = request.build_absolute_uri(
        reverse('records:scan_record', args=[health_record.qr_code_uuid])
    )
    qr = qrcode.QRCode(version=1, box_size=10, border=4)
    qr.add_data(scan_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode()
    return {
        'qr_image': f"data:image/png;base64,{encoded}",
        'scan_url': scan_url,
    }
