package com.expensetracker.sms;

import android.content.ContentResolver;
import android.database.Cursor;
import android.net.Uri;
import android.provider.Telephony;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.time.Instant;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;

public final class SmsInboxReader {
    private static final int MAX_MESSAGES = 500;
    private static final Uri INBOX_URI = Telephony.Sms.Inbox.CONTENT_URI;
    private static final String[] PROJECTION = {
            Telephony.Sms.ADDRESS,
            Telephony.Sms.BODY,
            Telephony.Sms.DATE
    };

    public JSONArray readBankMessages(
            ContentResolver contentResolver,
            List<String> allowedSenders
    ) throws JSONException {
        Set<String> normalizedSenders = new HashSet<>();
        for (String sender : allowedSenders) {
            normalizedSenders.add(normalizeSender(sender));
        }
        if (normalizedSenders.isEmpty()) {
            return new JSONArray();
        }

        StringBuilder placeholders = new StringBuilder();
        String[] selectionArgs = new String[normalizedSenders.size()];
        int index = 0;
        for (String sender : normalizedSenders) {
            if (placeholders.length() > 0) {
                placeholders.append(",");
            }
            placeholders.append("?");
            selectionArgs[index++] = sender;
        }
        String selection = "UPPER(address) IN (" + placeholders + ")";
        String sortOrder = Telephony.Sms.DATE + " DESC LIMIT " + MAX_MESSAGES;

        JSONArray messages = new JSONArray();
        try (Cursor cursor = contentResolver.query(
                INBOX_URI,
                PROJECTION,
                selection,
                selectionArgs,
                sortOrder
        )) {
            if (cursor == null) {
                throw new IllegalStateException(
                        "Could not read SMS inbox from the device."
                );
            }
            int senderColumn = cursor.getColumnIndexOrThrow(
                    Telephony.Sms.ADDRESS
            );
            int bodyColumn = cursor.getColumnIndexOrThrow(
                    Telephony.Sms.BODY
            );
            int dateColumn = cursor.getColumnIndexOrThrow(
                    Telephony.Sms.DATE
            );

            while (cursor.moveToNext() && messages.length() < MAX_MESSAGES) {
                String sender = cursor.getString(senderColumn);
                if (sender == null
                        || !normalizedSenders.contains(normalizeSender(sender))) {
                    continue;
                }
                String body = cursor.getString(bodyColumn);
                if (body == null || body.trim().isEmpty()
                        || body.length() > 5000) {
                    continue;
                }

                JSONObject message = new JSONObject();
                message.put("sender", sender);
                message.put("body", body);
                message.put(
                        "received_at",
                        Instant.ofEpochMilli(cursor.getLong(dateColumn))
                                .toString()
                );
                messages.put(message);
            }
        }
        return messages;
    }

    private String normalizeSender(String sender) {
        return sender.trim().toUpperCase(Locale.ROOT);
    }
}
