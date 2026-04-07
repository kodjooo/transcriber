from io import BytesIO


def test_healthcheck(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_upload_rejects_missing_file(client):
    response = client.post("/upload", files={})

    assert response.status_code == 422


def test_upload_rejects_invalid_extension(client):
    response = client.post(
        "/upload",
        files={"file": ("bad.txt", BytesIO(b"test"), "text/plain")},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Неподдерживаемый формат файла."


def test_upload_rejects_oversized_file(client):
    big_content = b"a" * ((25 * 1024 * 1024) + 1)
    response = client.post(
        "/upload",
        files={"file": ("audio.mp3", BytesIO(big_content), "audio/mpeg")},
    )

    assert response.status_code == 400
    assert "Размер файла превышает" in response.json()["detail"]


def test_full_success_flow(client):
    upload_response = client.post(
        "/upload",
        files={"file": ("audio.mp3", BytesIO(b"audio"), "audio/mpeg")},
    )
    assert upload_response.status_code == 200
    job_id = upload_response.json()["job_id"]

    transcribe_response = client.post(f"/transcribe/{job_id}")
    assert transcribe_response.status_code == 200

    status_response = client.get(f"/status/{job_id}")
    assert status_response.status_code == 200
    payload = status_response.json()
    assert payload["status"] == "completed"
    assert payload["download_url"] == f"/download/{job_id}"
    assert "Тестовая транскрибация" in payload["preview_text"]

    download_response = client.get(payload["download_url"])
    assert download_response.status_code == 200
    assert "attachment" in download_response.headers["content-disposition"].lower()


def test_transcribe_handles_invalid_job_id(client):
    response = client.post("/transcribe/missing-job")

    assert response.status_code == 404
    assert response.json()["detail"] == "Задача не найдена."


def test_status_handles_invalid_job_id(client):
    response = client.get("/status/missing-job")

    assert response.status_code == 404
    assert response.json()["detail"] == "Задача не найдена."


def test_download_handles_invalid_job_id(client):
    response = client.get("/download/missing-job")

    assert response.status_code == 404
    assert response.json()["detail"] == "Задача не найдена."


def test_failed_transcription_status(client):
    upload_response = client.post(
        "/upload",
        files={"file": ("audio.mp3", BytesIO(b"audio"), "audio/mpeg")},
    )
    job_id = upload_response.json()["job_id"]
    client.fake_transcription_service.should_fail = True

    transcribe_response = client.post(f"/transcribe/{job_id}")
    assert transcribe_response.status_code == 200

    status_response = client.get(f"/status/{job_id}")
    assert status_response.status_code == 200
    payload = status_response.json()
    assert payload["status"] == "failed"
    assert payload["error"] == "Тестовая ошибка OpenAI."
