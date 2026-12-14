/*
 * Copyright (C) 2026 The LineageOS Project
 *
 * SPDX-License-Identifier: Apache-2.0
 */

package org.lineageos.settings;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.hardware.display.DisplayManager;
import android.util.Log;
import android.view.Display;
import android.view.Display.HdrCapabilities;

import androidx.preference.PreferenceManager;

import org.lineageos.settings.autohbm.AutoHbmService;
import org.lineageos.settings.autohbm.HbmUtils;

public class BootCompletedReceiver extends BroadcastReceiver {

    private static final String TAG = "FuxiParts";
    private static final boolean DEBUG = true;

    @Override
    public void onReceive(final Context context, Intent intent) {
        if (intent == null || !Intent.ACTION_BOOT_COMPLETED.equals(intent.getAction())) {
            return;
        }
        if (DEBUG) {
            Log.d(TAG, "Received boot completed intent");
        }

        PreferenceManager.setDefaultValues(context, R.xml.auto_hbm, false);

        SharedPreferences prefs = PreferenceManager.getDefaultSharedPreferences(context);
        boolean autoHbmEnabled = prefs.getBoolean(Constants.KEY_AUTO_HBM, false);

        // Manual HBM is intentionally not restored after a reboot.
        if (!autoHbmEnabled && prefs.getBoolean(Constants.KEY_HBM_MANUAL, false)) {
            HbmUtils.disableManual(context);
        }

        try {
            AutoHbmService.update(context);
        } catch (Exception e) {
            Log.e(TAG, "Failed to restore Auto HBM state", e);
        }

        // The panel supports Dolby Vision, but the display HAL only reports
        // HDR10, HLG and HDR10+.
        try {
            DisplayManager displayManager = context.getSystemService(DisplayManager.class);
            if (displayManager != null) {
                displayManager.overrideHdrTypes(Display.DEFAULT_DISPLAY,
                        new int[] {HdrCapabilities.HDR_TYPE_DOLBY_VISION,
                                HdrCapabilities.HDR_TYPE_HDR10, HdrCapabilities.HDR_TYPE_HLG,
                                HdrCapabilities.HDR_TYPE_HDR10_PLUS});
            }
        } catch (Exception e) {
            Log.e(TAG, "Failed to override HDR types", e);
        }
    }
}
