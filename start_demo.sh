#!/bin/bash
# Quick demo launcher for Fraud Ring Simulation

echo "🎬 Starting Fraud Ring Simulation Demo"
echo "========================================"
echo ""

# Check if infrastructure is running
echo "✅ Checking infrastructure..."
docker ps | grep fraud-kafka > /dev/null
if [ $? -ne 0 ]; then
    echo "❌ Infrastructure not running. Starting..."
    make infra-up
    echo "⏳ Waiting for services to be healthy..."
    sleep 15
else
    echo "✅ Infrastructure already running"
fi

# Check Ollama
echo ""
echo "✅ Checking Ollama..."
ollama list | grep qwen2.5:0.5b > /dev/null
if [ $? -ne 0 ]; then
    echo "⏳ Pulling qwen2.5:0.5b model..."
    ollama pull qwen2.5:0.5b
else
    echo "✅ Ollama model ready"
fi

echo ""
echo "🚀 Demo Ready!"
echo ""
echo "Next steps:"
echo "1. Terminal 1: uv run python apps/driver/main.py --num-clients 20 --num-drivers 15 --num-fraud-rings 2"
echo "2. Terminal 2: uv run python apps/client/main.py"
echo "3. Browser: http://localhost:7474 (neo4j/fraudpassword)"
echo ""
echo "Or run: make run-driver (Terminal 1) and make run-client (Terminal 2)"
echo ""
echo "📖 See RUN_DEMO.md for detailed instructions"
echo ""
