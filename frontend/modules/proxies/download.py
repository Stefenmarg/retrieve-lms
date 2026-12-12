import httpx
from fastapi.responses import Response, StreamingResponse
from modules.api import BASE_URL, TIMEOUT, _auth_header
from nicegui import app
from starlette.background import BackgroundTask

# Streaming download proxy. The browser asks NiceGUI for the file and NiceGUI
# pipes the backend's response through chunk by chunk, so the browser starts
# receiving data immediately and the file is never held in memory in full.
#
# The caller (the click handler) MUST call ensure_fresh_access_token() first
# since a streamed response can't be retried after a 401.


@app.get("/download/{course_id}/{file_id}")
async def stream_course_file(course_id: int, file_id: int):
    headers = _auth_header()
    if not headers:
        return Response(status_code=401)

    # Timeouts apply per operation aka between chunks, not to the whole download
    client = httpx.AsyncClient(base_url=BASE_URL, timeout=httpx.Timeout(TIMEOUT))
    request = client.build_request(
        "GET", f"/api/v1/course/files/{course_id}/{file_id}", headers=headers
    )

    try:
        # Send a request to get the file download streamed responce
        upstream = await client.send(request, stream=True)
    except httpx.HTTPError:
        await client.aclose()
        return Response("Could not reach the backend", status_code=502)

    async def close():
        await upstream.aclose()
        await client.aclose()

    # If there was an error from  the backend let them pass as they are
    # they are small in length anyways
    if upstream.status_code != 200:
        # Set the header data as the header data revieved
        body = await upstream.aread()
        status = upstream.status_code
        media_type = upstream.headers.get("content-type")
        await close()
        return Response(body, status_code=status, media_type=media_type)

    # Set the browser's cache header as no-store
    out_headers = {"Cache-Control": "private, no-store"}
    if "content-disposition" in upstream.headers:
        out_headers["Content-Disposition"] = upstream.headers["content-disposition"]

    # Set the browser's header for the body's length
    length = upstream.headers.get("content-length", "")
    if length.isdigit():
        out_headers["Content-Length"] = length

    # Return the response
    return StreamingResponse(
        upstream.aiter_raw(),
        media_type=upstream.headers.get("content-type", "application/octet-stream"),
        headers=out_headers,
        background=BackgroundTask(close),
    )
