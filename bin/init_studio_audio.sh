#!/bin/bash

# --- CONFIGURATION ---
SINK_NAME="LibertyBroadcast"
EE_PRESET="Broadcast"  
# Dynamically locate the LibertySuite bin directory
BIN_DIR="$HOME/LibertySuite/bin"

# 1. Start EasyEffects in Service Mode (Headless)
if ! pgrep -x "easyeffects" > /dev/null; then
    echo "Starting EasyEffects Service..."
    easyeffects --gapplication-service --load-preset "$EE_PRESET" &
    
    # Give it a few seconds to spin up the virtual devices
    sleep 4
else
    echo "EasyEffects is already running."
fi

# 2. Build the Broadcast Bucket
if ! pactl list short sinks | grep -q "$SINK_NAME"; then
    echo "Creating $SINK_NAME Sink..."
    pactl load-module module-null-sink sink_name=$SINK_NAME sink_properties=device.description="Liberty_Broadcast_Master"
    
    # Locate the EasyEffects source
    EE_SOURCE=$(pactl list short sources | grep 'easyeffects_source' | awk '{print $2}' | head -n 1)
    
    if [ -z "$EE_SOURCE" ]; then
        echo "⚠️  EasyEffects Source not found! Falling back to Raw Mic."
        TARGET_SOURCE="@DEFAULT_SOURCE@"
    else
        echo "✅ Found Vocal Chain: $EE_SOURCE"
        TARGET_SOURCE="$EE_SOURCE"
    fi

    echo "Routing Vocal Chain to Broadcast..."
    pactl load-module module-loopback source=$TARGET_SOURCE sink=$SINK_NAME latency_msec=20
    
    echo "Routing Broadcast to Headphones..."
    pactl load-module module-loopback source=$SINK_NAME.monitor sink=@DEFAULT_SINK@ latency_msec=20
else
    echo "$SINK_NAME already active."
fi

# 3. Boost the Raw Hardware Mic
echo "Boosting Raw Mic Levels..."
pactl set-source-volume @DEFAULT_SOURCE@ 100% 

echo "Studio Ready. Mic is processed via EasyEffects '$EE_PRESET'."