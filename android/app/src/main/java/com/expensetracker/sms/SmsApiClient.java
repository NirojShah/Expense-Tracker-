package com.expensetracker.sms;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;

public final class SmsApiClient {
    private static final int MAX_RESPONSE_BYTES = 65536;

    public String login(String baseUrl, String email, String password)
            throws IOException, JSONException {
        JSONObject request = new JSONObject();
        request.put("email", email);
        request.put("password", password);
        JSONObject response = new JSONObject(
                send(baseUrl, "/auth/login", "POST", null, request.toString())
        );
        return response.getString("access_token");
    }

    public List<String> getBankSenders(String baseUrl, String token)
            throws IOException, JSONException {
        JSONObject response = new JSONObject(
                send(baseUrl, "/sms/bank-senders", "GET", token, null)
        );
        JSONArray senders = response.getJSONArray("senders");
        List<String> result = new ArrayList<>();
        for (int index = 0; index < senders.length(); index++) {
            result.add(senders.getString(index));
        }
        return result;
    }

    public JSONObject processMessages(
            String baseUrl,
            String token,
            JSONArray messages
    ) throws IOException, JSONException {
        JSONObject request = new JSONObject();
        request.put("messages", messages);
        return new JSONObject(
                send(baseUrl, "/sms/process", "POST", token, request.toString())
        );
    }

    private String send(
            String baseUrl,
            String path,
            String method,
            String token,
            String requestBody
    ) throws IOException {
        String normalizedBase = baseUrl.trim().replaceAll("/+$", "");
        URL url = new URL(normalizedBase + path);
        String protocol = url.getProtocol();
        boolean localEmulator = "http".equals(protocol)
                && "10.0.2.2".equals(url.getHost());
        if (!"https".equals(protocol) && !localEmulator) {
            throw new IOException("Use HTTPS for the API connection.");
        }

        HttpURLConnection connection =
                (HttpURLConnection) url.openConnection();
        try {
            connection.setRequestMethod(method);
            connection.setConnectTimeout(10000);
            connection.setReadTimeout(20000);
            connection.setRequestProperty("Accept", "application/json");
            if (token != null) {
                connection.setRequestProperty(
                        "Authorization",
                        "Bearer " + token
                );
            }
            if (requestBody != null) {
                connection.setDoOutput(true);
                connection.setRequestProperty(
                        "Content-Type",
                        "application/json; charset=utf-8"
                );
                byte[] body = requestBody.getBytes(StandardCharsets.UTF_8);
                connection.setFixedLengthStreamingMode(body.length);
                try (OutputStream output = connection.getOutputStream()) {
                    output.write(body);
                }
            }

            int status = connection.getResponseCode();
            InputStream responseStream = status < 400
                    ? connection.getInputStream()
                    : connection.getErrorStream();
            String response = readResponse(responseStream);
            if (status < 200 || status >= 300) {
                throw new IOException(
                        "API request failed (" + status + "): " + response
                );
            }
            return response;
        } finally {
            connection.disconnect();
        }
    }

    private String readResponse(InputStream input) throws IOException {
        if (input == null) {
            return "";
        }
        try (InputStream stream = input;
             ByteArrayOutputStream output = new ByteArrayOutputStream()) {
            byte[] buffer = new byte[4096];
            int total = 0;
            int count;
            while ((count = stream.read(buffer)) != -1) {
                total += count;
                if (total > MAX_RESPONSE_BYTES) {
                    throw new IOException("API response is too large.");
                }
                output.write(buffer, 0, count);
            }
            return new String(output.toByteArray(), StandardCharsets.UTF_8);
        }
    }
}
