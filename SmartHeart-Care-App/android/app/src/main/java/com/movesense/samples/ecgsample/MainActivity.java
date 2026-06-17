package com.movesense.samples.ecgsample;

import android.os.Bundle;
import android.util.Log;
import io.flutter.embedding.android.FlutterActivity;
import io.flutter.embedding.engine.FlutterEngine;
import io.flutter.plugin.common.MethodChannel;
import androidx.annotation.NonNull;

import com.google.gson.Gson;
import com.movesense.mds.Mds;
import com.movesense.mds.MdsConnectionListener;
import com.movesense.mds.MdsException;
import com.movesense.mds.MdsNotificationListener;
import com.movesense.mds.MdsSubscription;

public class MainActivity extends FlutterActivity implements MdsConnectionListener {
    private static final String CHANNEL = "ecg_channel";
    private static final String LOG_TAG = "MainActivity";

    // Movesense constants
    public static final String SCHEME_PREFIX = "suunto://";
    public static final String URI_EVENTLISTENER = "suunto://MDS/EventListener";
    public static final String URI_ECG_ROOT = "/Meas/ECG/";

    public static com.movesense.mds.Mds mMds;

    // State
    private String mConnectedSerial;
    private MdsSubscription mECGSubscription;
    private MdsSubscription mHRSubscription;
    private boolean mShouldCollectWhenConnected = false;
    private int mPendingSampleRate = 125;

    @Override
    public void configureFlutterEngine(@NonNull FlutterEngine flutterEngine) {
        super.configureFlutterEngine(flutterEngine);
        MethodChannel channel = new MethodChannel(flutterEngine.getDartExecutor().getBinaryMessenger(), CHANNEL);
        ECGBridge.setChannel(channel);

        channel.setMethodCallHandler(
                (call, result) -> {
                    switch (call.method) {
                        case "connect":
                            String macAddress = call.argument("address");
                            if (macAddress != null) {
                                Log.i(LOG_TAG, "Connecting to: " + macAddress);
                                try {
                                    if (mMds == null) {
                                        Log.w(LOG_TAG, "mMds was null. Initializing now.");
                                        mMds = new com.movesense.mds.Mds.Builder().build(getApplicationContext());
                                    }
                                    mMds.connect(macAddress, MainActivity.this);
                                    result.success(null);
                                } catch (SecurityException e) {
                                    Log.e(LOG_TAG, "SecurityException (missing Bluetooth permissions?): " + e.getMessage(), e);
                                    result.error("PERMISSION_DENIED", "Missing Bluetooth scan/connect permissions. Please grant permissions in Settings. Error: " + e.getMessage(), null);
                                } catch (Throwable e) {
                                    Log.e(LOG_TAG, "Throwable during mMds.connect: " + e.getMessage(), e);
                                    result.error("CONNECT_FAILED", "Failed to connect: " + e.getMessage(), null);
                                }
                            } else {
                                result.error("INVALID_ARGS", "Address is null", null);
                            }
                            break;

                        case "disconnect":
                            String macToDisco = call.argument("address");
                            if (macToDisco != null) {
                                try {
                                    if (mMds != null) {
                                        mMds.disconnect(macToDisco);
                                    }
                                    result.success(null);
                                } catch (Exception e) {
                                    Log.e(LOG_TAG, "Exception during mMds.disconnect: " + e.getMessage(), e);
                                    result.error("DISCONNECT_FAILED", "Failed to disconnect: " + e.getMessage(), null);
                                }
                            } else {
                                // Fallback try disconnect current
                                if (mConnectedSerial != null) {
                                    result.success(null);
                                } else {
                                    result.error("INVALID_ARGS", "Address is null", null);
                                }
                            }
                            break;

                        case "startECG": // Reusing this name for start streaming
                            int sampleRate = 125;
                            if (call.hasArgument("sampleRate")) {
                                sampleRate = call.argument("sampleRate");
                            }
                            try {
                                startCollection(sampleRate);
                                result.success(null);
                            } catch (Exception e) {
                                Log.e(LOG_TAG, "Exception during startCollection: " + e.getMessage(), e);
                                result.error("START_ECG_FAILED", "Failed to start ECG: " + e.getMessage(), null);
                            }
                            break;

                        case "stopECG":
                            try {
                                stopCollection();
                                result.success(null);
                            } catch (Exception e) {
                                Log.e(LOG_TAG, "Exception during stopCollection: " + e.getMessage(), e);
                                result.error("STOP_ECG_FAILED", "Failed to stop ECG: " + e.getMessage(), null);
                            }
                            break;

                        default:
                            result.notImplemented();
                            break;
                    }
                });
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        mMds = new com.movesense.mds.Mds.Builder().build(getApplicationContext());
    }

    // -- MDS Subscription Logic (From ECGActivity) --

    private void startCollection(int sampleRate) {
        if (mConnectedSerial == null) {
            Log.w(LOG_TAG, "Cannot start ECG yet: connection pending. Queueing for onConnectionComplete.");
            mShouldCollectWhenConnected = true;
            mPendingSampleRate = sampleRate;
            return;
        }

        mShouldCollectWhenConnected = false; // Connection is established, clear queue flag
        stopCollection(); // Safety clear

        // /Meas/ECG/125
        StringBuilder sb = new StringBuilder();
        String strContract = sb.append("{\"Uri\": \"")
                .append(mConnectedSerial)
                .append(URI_ECG_ROOT)
                .append(sampleRate)
                .append("\"}")
                .toString();

        Log.d(LOG_TAG, "Subscribing to: " + strContract);

        mECGSubscription = mMds.builder().build(this).subscribe(URI_EVENTLISTENER,
                strContract, new MdsNotificationListener() {
                    @Override
                    public void onNotification(String data) {
                        try {
                            ECGResponse ecgResponse = new Gson().fromJson(data, ECGResponse.class);
                            if (ecgResponse != null && ecgResponse.body != null && ecgResponse.body.samples != null) {
                                for (int sample : ecgResponse.body.samples) {
                                    ECGBridge.sendSample(sample);
                                }
                            }
                        } catch (Exception e) {
                            Log.e(LOG_TAG, "Error parsing ECG response: " + e.getMessage(), e);
                        }
                    }

                    @Override
                    public void onError(MdsException error) {
                        Log.e(LOG_TAG, "Subscription Error: ", error);
                    }
                });

        // Also subscribe to Heart Rate
        enableHRSubscription();
    }

    private void enableHRSubscription() {
        if (mConnectedSerial == null)
            return;

        unsubscribeHR();

        // /Meas/HR
        String strContract = "{\"Uri\": \"" + mConnectedSerial + "/Meas/HR\"}";
        Log.d(LOG_TAG, "Subscribing HR to: " + strContract);

        mHRSubscription = mMds.builder().build(this).subscribe(URI_EVENTLISTENER,
                strContract, new MdsNotificationListener() {
                    @Override
                    public void onNotification(String data) {
                        Log.d(LOG_TAG, "HR Data: " + data);
                        try {
                            HRResponse hrResponse = new Gson().fromJson(data, HRResponse.class);
                            if (hrResponse != null && hrResponse.body != null) {
                                int hr = (int) hrResponse.body.average;
                                ECGBridge.sendHR(hr);
                            }
                        } catch (Exception e) {
                            Log.e(LOG_TAG, "Error parsing HR response: " + e.getMessage(), e);
                        }
                    }

                    @Override
                    public void onError(MdsException error) {
                        Log.e(LOG_TAG, "HR Subscription Error: ", error);
                    }
                });
    }

    private void stopCollection() {
        mShouldCollectWhenConnected = false;
        if (mECGSubscription != null) {
            mECGSubscription.unsubscribe();
            mECGSubscription = null;
        }
        unsubscribeHR();
    }

    private void unsubscribeHR() {
        if (mHRSubscription != null) {
            mHRSubscription.unsubscribe();
            mHRSubscription = null;
        }
    }

    // -- MDS Connection Listeners --

    @Override
    public void onConnect(String s) {
        Log.d(LOG_TAG, "onConnect: " + s);
    }

    @Override
    public void onConnectionComplete(String macAddress, String serial) {
        Log.d(LOG_TAG, "onConnectionComplete: " + serial);
        mConnectedSerial = serial;

        if (mShouldCollectWhenConnected) {
            Log.i(LOG_TAG, "Connection completed asynchronously. Triggering deferred startCollection.");
            runOnUiThread(() -> {
                startCollection(mPendingSampleRate);
            });
        }
    }

    @Override
    public void onError(MdsException e) {
        Log.e(LOG_TAG, "Connection Error: ", e);
    }

    @Override
    public void onDisconnect(String bleAddress) {
        Log.d(LOG_TAG, "onDisconnect: " + bleAddress);
        mConnectedSerial = null;
        stopCollection();
        ECGBridge.sendDisconnect();
    }
}
