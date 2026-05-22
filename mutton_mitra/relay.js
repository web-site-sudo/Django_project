const WebSocket = require('ws');
const { spawn } = require('child_process');
const url = require('url');

const wss = new WebSocket.Server({ port: 8081 });
console.log("WebSocket server running on ws://localhost:8081");

function startFFmpeg(streamKey, ws) {
    const ffmpeg = spawn("C:\\ffmpeg\\bin\\ffmpeg.exe", [
        "-i", "pipe:0",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-tune", "zerolatency",
        "-c:a", "aac",
        "-b:a", "64k",
        "-f", "flv",
        "-r", "15",
        "-g", "60",
        "-bufsize", "2000k",
        "-maxrate", "2000k",
        `rtmp://127.0.0.1/live/${streamKey}`
    ]);

    ffmpeg.stderr.on('data', (data) => {
        console.log(`FFmpeg Output: ${data}`);
    });

    ffmpeg.on('exit', (code, signal) => {
        console.log(`FFmpeg exited with code ${code} and signal ${signal}`);
        if (code !== 0 && ws.readyState === WebSocket.OPEN) {
            console.log(`Restarting FFmpeg for stream ${streamKey}...`);
            startFFmpeg(streamKey, ws); // Restart FFmpeg on failure
        }
    });

    return ffmpeg;
}

wss.on('connection', (ws, req) => {
    const params = new URLSearchParams(url.parse(req.url).query);
    const streamKey = params.get('stream_key');

    if (!streamKey) {
        console.log("No stream key provided. Closing connection.");
        ws.close();
        return;
    }

    console.log(`Client connected with Stream Key: ${streamKey}`);

    let ffmpeg = startFFmpeg(streamKey, ws);

    ws.isAlive = true;
    ws.on('pong', () => ws.isAlive = true);

    const interval = setInterval(() => {
        if (!ws.isAlive) {
            console.log("WebSocket timeout, terminating connection.");
            ws.terminate();
        }
        ws.isAlive = false;
        ws.ping();
    }, 30000);

    ws.on('message', (message, isBinary) => {
        if (isBinary && ffmpeg.stdin.writable) {
            if (ffmpeg.stdin.writableLength > 1024 * 1024) { // Increase buffer limit to 1MB
                console.log("FFmpeg input buffer full. Dropping frames...");
            } else {
                ffmpeg.stdin.write(message);
            }
        }
    });

    ws.on('close', () => {
        console.log(`Client with Stream Key: ${streamKey} disconnected`);
        clearInterval(interval);
        ffmpeg.stdin.end();
        ffmpeg.kill('SIGINT');
    });
});