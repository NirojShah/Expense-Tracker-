package com.expensetracker.sms;

import android.app.Activity;
import android.os.Bundle;
import android.widget.TextView;

public final class MainActivity extends Activity {
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        TextView message = new TextView(this);
        message.setText("Expense Tracker SMS companion");
        message.setPadding(32, 32, 32, 32);
        setContentView(message);
    }
}
