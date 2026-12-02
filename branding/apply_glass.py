"""Alive Play glass home screen (framework-only Java, no extra libraries).
Creates a new launcher activity with the user's logo, name and glass buttons,
and hides the original VLC launcher entry. Run from the repo root, after apply_branding.py."""
import re
import pathlib
from xml.sax.saxutils import escape
from PIL import Image

ROOT = pathlib.Path(".")
NAMESPACE = "org.videolan.vlc"
APP = ROOT / "application" / "app" / "src" / "main"
RES = APP / "res"
JAVA_DIR = APP / "java" / "org" / "aliveplay" / "tv"
APP_MANIFEST = APP / "AndroidManifest.xml"
ACT = "org.aliveplay.tv.AliveHomeActivity"

brand = ROOT / "branding" / "brand.txt"
dev_name = brand.read_text().strip().splitlines()[0].strip() if brand.exists() and brand.read_text().strip() else ""

# ---- find original launcher activity ----
manifests = [p for p in ROOT.glob("application/**/AndroidManifest.xml") if "/build/" not in str(p)]
vlc_launcher = None
is_alias = False
for m in manifests:
    txt = m.read_text(errors="ignore")
    idx = txt.find("LEANBACK_LAUNCHER")
    if idx < 0:
        continue
    a = txt.rfind("<activity", 0, idx)
    b = txt.rfind("<activity-alias", 0, idx)
    start = max(a, b)
    is_alias = b > a
    mm = re.search(r'android:name="([^"]+)"', txt[start:idx])
    if mm:
        vlc_launcher = mm.group(1)
        if vlc_launcher.startswith("."):
            vlc_launcher = NAMESPACE + vlc_launcher
        print("original launcher:", vlc_launcher, "(alias)" if is_alias else "", "in", m)
        break
if not vlc_launcher:
    vlc_launcher = NAMESPACE + ".StartActivity"
    print("WARN: launcher not found, assuming", vlc_launcher)
PLAYER = NAMESPACE + ".gui.video.VideoPlayerActivity"

# ---- resources ----
logo = Image.open(ROOT / "branding" / "alive_play.png").convert("RGB")
w = 640
logo = logo.resize((w, int(logo.height * w / logo.width)), Image.LANCZOS)
(RES / "drawable-nodpi").mkdir(parents=True, exist_ok=True)
logo.save(RES / "drawable-nodpi" / "alive_logo.png")

def android_str(s):
    return escape(s).replace("'", "\\'")

(RES / "values").mkdir(parents=True, exist_ok=True)
(RES / "values" / "alive_home.xml").write_text(
    '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
    f'    <string name="alive_developer_name">{android_str(dev_name)}</string>\n'
    '    <string name="alive_open_video">Open Video</string>\n'
    '    <string name="alive_library">Video Library</string>\n'
    '</resources>\n')

# ---- java ----
JAVA = r'''package org.aliveplay.tv;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

/** Alive Play home: glass look, D-pad friendly, no extra libraries. */
public class AliveHomeActivity extends Activity {
    private static final int REQ_PICK = 4101;
    private static final String VLC_LAUNCHER = "@@VLC_LAUNCHER@@";
    private static final String PLAYER = "@@PLAYER@@";

    private int dp(int v) {
        return Math.round(v * getResources().getDisplayMetrics().density);
    }

    private int resId(String name, String type) {
        return getResources().getIdentifier(name, type, getPackageName());
    }

    private String str(String name, String fallback) {
        int id = resId(name, "string");
        return id == 0 ? fallback : getString(id);
    }

    private GradientDrawable glow(int color) {
        GradientDrawable g = new GradientDrawable();
        g.setGradientType(GradientDrawable.RADIAL_GRADIENT);
        g.setGradientRadius(dp(360));
        g.setColors(new int[]{color, 0x00000000});
        return g;
    }

    private GradientDrawable glass(boolean focused, int radiusDp) {
        GradientDrawable g = new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM,
                focused ? new int[]{0x70FFFFFF, 0x36FFFFFF} : new int[]{0x30FFFFFF, 0x12FFFFFF});
        g.setCornerRadius(dp(radiusDp));
        g.setStroke(dp(focused ? 2 : 1), focused ? 0xDDFFFFFF : 0x44FFFFFF);
        return g;
    }

    private TextView glassButton(String label, View.OnClickListener click) {
        final TextView t = new TextView(this);
        t.setText(label);
        t.setTextColor(Color.WHITE);
        t.setTextSize(18);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        t.setGravity(Gravity.CENTER);
        t.setPadding(dp(40), dp(16), dp(40), dp(16));
        t.setFocusable(true);
        t.setClickable(true);
        t.setBackground(glass(false, 60));
        t.setOnClickListener(click);
        t.setOnFocusChangeListener(new View.OnFocusChangeListener() {
            @Override public void onFocusChange(View v, boolean has) {
                v.setBackground(glass(has, 60));
                v.animate().scaleX(has ? 1.08f : 1f).scaleY(has ? 1.08f : 1f).setDuration(160).start();
            }
        });
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        lp.setMargins(dp(14), 0, dp(14), 0);
        t.setLayoutParams(lp);
        return t;
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        FrameLayout root = new FrameLayout(this);
        root.setBackground(new GradientDrawable(GradientDrawable.Orientation.TL_BR,
                new int[]{0xFF04060B, 0xFF0A1424, 0xFF020306}));

        View glow1 = new View(this);
        glow1.setBackground(glow(0x331E6BFF));
        root.addView(glow1, new FrameLayout.LayoutParams(dp(720), dp(720), Gravity.TOP | Gravity.START));
        View glow2 = new View(this);
        glow2.setBackground(glow(0x2A8A3DFF));
        root.addView(glow2, new FrameLayout.LayoutParams(dp(720), dp(720), Gravity.BOTTOM | Gravity.END));

        LinearLayout col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        col.setGravity(Gravity.CENTER);

        ImageView logo = new ImageView(this);
        int logoId = resId("alive_logo", "drawable");
        if (logoId != 0) logo.setImageResource(logoId);
        logo.setScaleType(ImageView.ScaleType.FIT_CENTER);
        logo.setPadding(dp(10), dp(10), dp(10), dp(10));
        logo.setBackground(glass(false, 36));
        col.addView(logo, new LinearLayout.LayoutParams(dp(230), dp(230)));

        TextView title = new TextView(this);
        title.setText(str("app_name", "Alive Play"));
        title.setTextColor(Color.WHITE);
        title.setTextSize(36);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams tlp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        tlp.topMargin = dp(18);
        col.addView(title, tlp);

        String dev = str("alive_developer_name", "");
        if (dev.length() > 0) {
            TextView by = new TextView(this);
            by.setText("by " + dev);
            by.setTextColor(0xB3FFFFFF);
            by.setTextSize(16);
            by.setGravity(Gravity.CENTER);
            col.addView(by, new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT));
        }

        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setGravity(Gravity.CENTER);
        TextView open = glassButton(str("alive_open_video", "Open Video"), new View.OnClickListener() {
            @Override public void onClick(View v) { pickVideo(); }
        });
        TextView lib = glassButton(str("alive_library", "Video Library"), new View.OnClickListener() {
            @Override public void onClick(View v) { openLibrary(); }
        });
        row.addView(open);
        row.addView(lib);
        LinearLayout.LayoutParams rlp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        rlp.topMargin = dp(36);
        col.addView(row, rlp);

        root.addView(col, new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT));
        setContentView(root);
        lib.requestFocus();
    }

    private void pickVideo() {
        try {
            Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
            i.addCategory(Intent.CATEGORY_OPENABLE);
            i.setType("video/*");
            startActivityForResult(i, REQ_PICK);
        } catch (ActivityNotFoundException e) {
            Toast.makeText(this, "File picker not available on this TV", Toast.LENGTH_LONG).show();
            openLibrary();
        }
    }

    private void openLibrary() {
        try {
            Intent i = new Intent();
            i.setClassName(getPackageName(), VLC_LAUNCHER);
            startActivity(i);
        } catch (Exception e) {
            Toast.makeText(this, "Could not open library", Toast.LENGTH_LONG).show();
        }
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == REQ_PICK && resultCode == RESULT_OK && data != null && data.getData() != null) {
            try {
                Intent play = new Intent(Intent.ACTION_VIEW);
                play.setDataAndType(data.getData(), "video/*");
                play.setClassName(getPackageName(), PLAYER);
                play.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                startActivity(play);
            } catch (Exception e) {
                Toast.makeText(this, "Could not play this video", Toast.LENGTH_LONG).show();
            }
        }
    }
}
'''
JAVA = JAVA.replace("@@VLC_LAUNCHER@@", vlc_launcher).replace("@@PLAYER@@", PLAYER)
JAVA_DIR.mkdir(parents=True, exist_ok=True)
(JAVA_DIR / "AliveHomeActivity.java").write_text(JAVA)
print("java written")

# ---- manifest ----
hide = ""
if not is_alias:
    hide = (f'        <activity android:name="{vlc_launcher}" tools:node="merge">\n'
            '            <intent-filter tools:node="removeAll" />\n'
            '        </activity>\n')
BLOCK = (f'        <activity\n'
         f'            android:name="{ACT}"\n'
         '            android:exported="true"\n'
         '            android:label="@string/app_name"\n'
         '            android:theme="@android:style/Theme.Black.NoTitleBar.Fullscreen">\n'
         '            <intent-filter>\n'
         '                <action android:name="android.intent.action.MAIN" />\n'
         '                <category android:name="android.intent.category.LAUNCHER" />\n'
         '                <category android:name="android.intent.category.LEANBACK_LAUNCHER" />\n'
         '            </intent-filter>\n'
         '        </activity>\n' + hide)

if APP_MANIFEST.exists():
    t = APP_MANIFEST.read_text()
    if "AliveHomeActivity" in t:
        print("manifest already patched")
    else:
        if "xmlns:tools" not in t:
            t = t.replace("<manifest", '<manifest xmlns:tools="http://schemas.android.com/tools"', 1)
        if "</application>" in t:
            t = t.replace("</application>", BLOCK + "    </application>", 1)
        elif re.search(r"<application[^>]*/>", t):
            t = re.sub(r"<application([^>]*)/>", lambda m: f"<application{m.group(1)}>\n{BLOCK}    </application>", t, count=1)
        else:
            t = t.replace("</manifest>", "    <application>\n" + BLOCK + "    </application>\n</manifest>", 1)
        APP_MANIFEST.write_text(t)
        print("manifest patched:", APP_MANIFEST)
else:
    APP_MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    APP_MANIFEST.write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<manifest xmlns:android="http://schemas.android.com/apk/res/android"\n'
        '    xmlns:tools="http://schemas.android.com/tools">\n'
        '    <application>\n' + BLOCK + '    </application>\n</manifest>\n')
    print("manifest created:", APP_MANIFEST)
print("developer name:", repr(dev_name))
