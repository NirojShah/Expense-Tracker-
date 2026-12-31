package com.expensetracker.sms;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.pm.PackageManager;
import android.os.Bundle;
import android.text.InputType;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.IOException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public final class MainActivity extends Activity {
    private static final int READ_SMS_REQUEST = 41;
    private static final String CONSENT_PREFERENCE = "sms_processing_consent";

    private final ExecutorService executor = Executors.newSingleThreadExecutor();
    private final SmsApiClient apiClient = new SmsApiClient();
    private final SmsInboxReader inboxReader = new SmsInboxReader();

    private EditText apiUrlInput;
    private EditText emailInput;
    private EditText passwordInput;
    private Button loginButton;
    private Button syncButton;
    private TextView statusText;
    private String accessToken;
    private String authenticatedBaseUrl;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        buildScreen();
    }

    private void buildScreen() {
        int padding = (int) (getResources().getDisplayMetrics().density * 20);
        LinearLayout content = new LinearLayout(this);
        content.setOrientation(LinearLayout.VERTICAL);
        content.setPadding(padding, padding, padding, padding);

        TextView title = new TextView(this);
        title.setText("Expense Tracker SMS sync");
        title.setTextSize(22);
        content.addView(title);

        TextView privacy = new TextView(this);
        privacy.setText(
                "Sync is manual. Only messages from configured bank sender IDs "
                        + "are sent securely to the API. It processes message text "
                        + "without storing it."
        );
        addSpacedView(content, privacy);

        apiUrlInput = new EditText(this);
        apiUrlInput.setSingleLine(true);
        apiUrlInput.setHint("HTTPS API base URL");
        apiUrlInput.setInputType(
                InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI
        );
        addSpacedView(content, apiUrlInput);

        emailInput = new EditText(this);
        emailInput.setSingleLine(true);
        emailInput.setHint("Account email");
        emailInput.setInputType(
                InputType.TYPE_CLASS_TEXT
                        | InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS
        );
        addSpacedView(content, emailInput);

        passwordInput = new EditText(this);
        passwordInput.setSingleLine(true);
        passwordInput.setHint("Password");
        passwordInput.setInputType(
                InputType.TYPE_CLASS_TEXT
                        | InputType.TYPE_TEXT_VARIATION_PASSWORD
        );
        addSpacedView(content, passwordInput);

        loginButton = new Button(this);
        loginButton.setText("Sign in");
        loginButton.setOnClickListener(view -> signIn());
        addSpacedView(content, loginButton);

        syncButton = new Button(this);
        syncButton.setText("Read and process bank SMS");
        syncButton.setOnClickListener(view -> requestSyncConsent());
        addSpacedView(content, syncButton);

        statusText = new TextView(this);
        statusText.setText("Sign in to continue.");
        addSpacedView(content, statusText);

        ScrollView scrollView = new ScrollView(this);
        scrollView.addView(content);
        setContentView(scrollView);
    }

    private void addSpacedView(LinearLayout parent, android.view.View child) {
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
        );
        params.topMargin = (int) (
                getResources().getDisplayMetrics().density * 12
        );
        parent.addView(child, params);
    }

    private void signIn() {
        if (accessToken != null) {
            signOut();
            return;
        }
        String baseUrl = apiUrlInput.getText().toString().trim();
        String email = emailInput.getText().toString().trim();
        String password = passwordInput.getText().toString();
        if (baseUrl.isEmpty() || email.isEmpty() || password.isEmpty()) {
            statusText.setText("Enter the API URL, email, and password.");
            return;
        }

        runRequest("Signing in...", () -> {
            String token = apiClient.login(baseUrl, email, password);
            accessToken = token;
            authenticatedBaseUrl = baseUrl;
            runOnUiThread(() -> {
                passwordInput.setText("");
                apiUrlInput.setEnabled(false);
                emailInput.setEnabled(false);
                loginButton.setText("Sign out");
            });
            return "Signed in. SMS sync starts only when you tap the sync button.";
        });
    }

    private void signOut() {
        accessToken = null;
        authenticatedBaseUrl = null;
        apiUrlInput.setEnabled(true);
        emailInput.setEnabled(true);
        passwordInput.setEnabled(true);
        loginButton.setText("Sign in");
        statusText.setText("Signed out. Sign in to continue.");
    }

    private void requestSyncConsent() {
        if (accessToken == null) {
            statusText.setText("Sign in before syncing messages.");
            return;
        }
        if (!getPreferences(MODE_PRIVATE)
                .getBoolean(CONSENT_PREFERENCE, false)) {
            showSyncConsent();
            return;
        }
        requestSmsPermissionOrSync();
    }

    private void showSyncConsent() {
        new AlertDialog.Builder(this)
                .setTitle("Allow bank SMS processing")
                .setMessage(
                        "This app will read inbox messages only from bank "
                                + "sender IDs configured by your API. When you "
                                + "tap sync, matching message text is sent to "
                                + "that API over HTTPS (except local Android "
                                + "emulator development) for transaction "
                                + "processing. The API does not store the "
                                + "message text. Continue?"
                )
                .setNegativeButton("Cancel", (dialog, which) -> {
                    statusText.setText("SMS processing was not authorized.");
                })
                .setPositiveButton("Continue", (dialog, which) -> {
                    getPreferences(MODE_PRIVATE)
                            .edit()
                            .putBoolean(CONSENT_PREFERENCE, true)
                            .apply();
                    requestSmsPermissionOrSync();
                })
                .show();
    }

    private void requestSmsPermissionOrSync() {
        if (checkSelfPermission(Manifest.permission.READ_SMS)
                == PackageManager.PERMISSION_GRANTED) {
            syncMessages();
            return;
        }
        requestPermissions(
                new String[]{Manifest.permission.READ_SMS},
                READ_SMS_REQUEST
        );
    }

    private void syncMessages() {
        String baseUrl = authenticatedBaseUrl;
        String token = accessToken;
        runRequest("Reading configured bank messages...", () -> {
            JSONArray messages = inboxReader.readBankMessages(
                    getContentResolver(),
                    apiClient.getBankSenders(baseUrl, token)
            );
            if (messages.length() == 0) {
                return "No messages from configured bank senders were found.";
            }

            JSONObject result = apiClient.processMessages(
                    baseUrl,
                    token,
                    messages
            );
            return "Processed " + result.getJSONArray("transactions").length()
                    + " transactions.\nDebit total: "
                    + result.getString("debit_total")
                    + "\nCredit total: "
                    + result.getString("credit_total");
        });
    }

    private void runRequest(String progress, ApiTask task) {
        loginButton.setEnabled(false);
        syncButton.setEnabled(false);
        statusText.setText(progress);
        executor.execute(() -> {
            String result;
            try {
                result = task.run();
            } catch (IOException | JSONException | SecurityException
                     | IllegalStateException error) {
                result = "Request failed: " + error.getMessage();
            }
            String finalResult = result;
            runOnUiThread(() -> {
                loginButton.setEnabled(true);
                syncButton.setEnabled(true);
                statusText.setText(finalResult);
            });
        });
    }

    @Override
    public void onRequestPermissionsResult(
            int requestCode,
            String[] permissions,
            int[] grantResults
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode != READ_SMS_REQUEST) {
            return;
        }
        if (grantResults.length > 0
                && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
            syncMessages();
        } else {
            statusText.setText(
                    "SMS permission was denied. No messages were read."
            );
        }
    }

    @Override
    protected void onDestroy() {
        executor.shutdownNow();
        super.onDestroy();
    }

    private interface ApiTask {
        String run() throws IOException, JSONException;
    }
}
