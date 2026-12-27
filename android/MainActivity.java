package local.friend.larry;

import android.app.*;
import android.content.*;
import android.content.res.ColorStateList;
import android.graphics.Typeface;
import android.os.*;
import android.text.InputType;
import android.view.*;
import android.widget.*;
import org.json.*;
import javax.net.ssl.*;
import java.io.*;
import java.net.*;
import java.security.KeyStore;
import java.security.cert.CertificateFactory;
import java.security.cert.X509Certificate;
import java.util.concurrent.Executors;
import java.util.concurrent.ExecutorService;
import static java.nio.charset.StandardCharsets.UTF_8;

public class MainActivity extends Activity {
    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private LinearLayout page;
    private ScrollView scroll;
    private TextView status;
    private EditText password, draft;
    private SSLSocketFactory tls;
    private boolean busy;
    private static final int INK = 0xff142e32, TEAL = 0xff00665c;

    private int dp(int n) { return Math.round(n * getResources().getDisplayMetrics().density); }

    private TextView label(String text, int size) {
        TextView v = new TextView(this);
        v.setText(text);
        v.setTextSize(size);
        v.setTextColor(INK);
        v.setPadding(0, dp(12), 0, dp(6));
        if (size >= 22) v.setTypeface(Typeface.DEFAULT_BOLD);
        page.addView(v);
        return v;
    }

    private EditText field(String hint) {
        EditText v = new EditText(this);
        v.setHint(hint);
        v.setTextColor(INK);
        v.setHintTextColor(0xff4b6164);
        v.setMinHeight(dp(52));
        v.setSaveEnabled(false);
        v.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);
        page.addView(v);
        return v;
    }

    private void button(String name, boolean primary, Runnable action) {
        Button b = new Button(this);
        b.setText(name);
        b.setAllCaps(false);
        b.setMinHeight(dp(54));
        b.setBackgroundTintList(ColorStateList.valueOf(primary ? TEAL : 0xffdcece8));
        b.setTextColor(primary ? 0xffffffff : INK);
        b.setOnClickListener(v -> { if (!busy) action.run(); });
        page.addView(b);
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        scroll = new ScrollView(this);
        scroll.setBackgroundColor(0xfff7faf8);
        scroll.setOnApplyWindowInsetsListener((v,i) -> {
            v.setPadding(dp(22)+i.getSystemWindowInsetLeft(), dp(18)+i.getSystemWindowInsetTop(),
                    dp(22)+i.getSystemWindowInsetRight(), dp(24)+i.getSystemWindowInsetBottom());
            return i;
        });
        page = new LinearLayout(this);
        page.setOrientation(LinearLayout.VERTICAL);
        scroll.addView(page);
        setContentView(scroll);
        login();
    }

    private void heading(String note) {
        page.removeAllViews();
        label("Larry", 34);
        status = label(note, 16);
        status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        scroll.scrollTo(0, 0);
    }

    private void login() {
        tls = null;
        draft = null;
        heading("Connect over USB");
        label("Start Larry on your PC. Select its public server.crt file from this phone.", 17);
        button("Choose public certificate", false, () -> startActivityForResult(
                new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"), 1));
        password = field("Session password");
        password.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        button("Connect", true, () -> {
            if (tls == null || !password.getText().toString().matches("[!-~]{20,128}"))
                status.setText("Choose the certificate and enter the PC session password.");
            else send("list", 0, "");
        });
    }

    @Override protected void onActivityResult(int code, int result, Intent intent) {
        super.onActivityResult(code, result, intent);
        if (code != 1 || result != RESULT_OK || intent == null) return;
        tls = null;
        try (InputStream in = getContentResolver().openInputStream(intent.getData())) {
            X509Certificate cert = (X509Certificate) CertificateFactory.getInstance("X.509").generateCertificate(in);
            cert.checkValidity();
            KeyStore store = KeyStore.getInstance(KeyStore.getDefaultType());
            store.load(null, null);
            store.setCertificateEntry("pc", cert);
            TrustManagerFactory tm = TrustManagerFactory.getInstance(TrustManagerFactory.getDefaultAlgorithm());
            tm.init(store);
            SSLContext ctx = SSLContext.getInstance("TLS");
            ctx.init(null, tm.getTrustManagers(), null);
            tls = ctx.getSocketFactory();
            status.setText("Certificate loaded. Enter your session password.");
        } catch (Exception e) { status.setText("Cannot read certificate. Choose a valid server.crt."); }
    }

    private void review(String op, long id, String title) {
        new AlertDialog.Builder(this).setTitle(op + " this goal?").setMessage(title)
            .setNegativeButton("Cancel", null)
            .setPositiveButton(op, (dialog, which) -> send(op.toLowerCase(java.util.Locale.ROOT), id, title)).show();
    }

    private void confirm(String title, String message, String action, Runnable approved) {
        new AlertDialog.Builder(this).setTitle(title).setMessage(message)
                .setNegativeButton("Cancel", null)
                .setPositiveButton(action, (dialog, which) -> { if (!busy) approved.run(); }).show();
    }

    private void research(JSONObject lab, boolean search, String keep) throws JSONException {
        boolean enabled = lab.getBoolean("enabled");
        String scope = lab.getString("scope");
        long version = lab.getLong("generation");
        button("Back to goals", false, () -> send("list", 0, ""));
        label("Research", 26);
        label(enabled ? "Daily review on · Next " + lab.getString("next") : "Daily review paused", 17);
        if (enabled) {
            button("Pause research", false, () -> send("pause", 0, ""));
        } else if (!scope.isEmpty()) {
            button("Enable daily review", true, () -> confirm("Start daily research?",
                    "While the PC service runs, read these sources every 24 hours for all active and future approved goals. " +
                    "Public sites see your PC request. Goal text stays on the PC. Findings need your review.\n\n" + scope,
                    "Enable", () -> send("enable", version, scope)));
        }
        label(scope.isEmpty() ? "Add sources on the PC with --source, then restart Larry." : scope, 15).setTextIsSelectable(true);
        String brief = lab.getString("brief");
        if (!brief.isEmpty()) {
            label("Daily advice · Verify before use", 20);
            label(brief, 17).setTextIsSelectable(true);
        }
        draft = field("Search retained findings");
        draft.setText(keep);
        button("Search memory", false, () -> send("recall", 0, draft.getText().toString()));
        button(search ? "Show review queue" : "Refresh queue", false, () -> send("research", 0, ""));
        label(lab.getInt("pending") + " to review · " + lab.getInt("kept") + " retained", 22);
        JSONArray items = lab.getJSONArray("items");
        if (items.length() == 0)
            label(search ? "No matching findings." : "New evidence appears here after a review.", 16);
        for (int i=0; i<items.length(); i++) {
            JSONObject item = items.getJSONObject(i);
            long id = item.getLong("id");
            String source = item.getString("source");
            String excerpt = item.getString("excerpt");
            String goal = item.getString("title");
            boolean pending = item.getString("state").equals("REVIEW");
            label("#" + id + (pending ? " · Unverified" : " · Retained") + " · " +
                    android.text.format.DateFormat.format("MMM d, yyyy", item.getLong("collected") * 1000L), 15).setTextColor(TEAL);
            label(goal, 19);
            label(source, 15).setTextIsSelectable(true);
            label(excerpt, 17).setTextIsSelectable(true);
            if (pending) {
                button("Retain in memory", true, () -> confirm("Keep finding #" + id + "?",
                        "Available to memory search and optional model advice.\n\n" + source + "\n\n" + excerpt,
                        "Retain", () -> send("retain", id, excerpt)));
                button("Dismiss", false, () -> confirm("Dismiss finding #" + id + "?", excerpt,
                        "Dismiss", () -> send("dismiss", id, excerpt)));
            } else {
                String follow = "Verify finding #" + id + " independently · " +
                        goal.substring(0, goal.offsetByCodePoints(0, Math.min(175, goal.codePointCount(0, goal.length()))));
                button("Propose follow-up", false, () -> confirm("Add a pending goal?",
                        follow, "Propose", () -> send("propose", 0, follow)));
                button("Remove from memory", false, () -> confirm("Remove finding #" + id + "?",
                        excerpt, "Remove", () -> send("forget", id, excerpt)));
            }
        }
        label("Research activity", 22);
        JSONArray events = lab.getJSONArray("events");
        for (int i=0; i<events.length(); i++) label(events.getString(i), 15);
        button("Disconnect", false, () -> { password.setText(""); login(); });
    }

    private void show(JSONObject data, String keep) throws JSONException {
        heading("USB connected   /   " + data.getString("owner"));
        String answer = data.getString("answer");
        JSONObject lab = data.getJSONObject("lab");
        if (lab.has("items")) {
            if (!answer.isEmpty()) status.setText(answer);
            research(lab, data.getString("kind").equals("recall"), keep);
            return;
        }
        button("Research & memory · " + lab.getInt("pending") + " to review", false,
                () -> send("research", 0, ""));
        if (lab.getBoolean("enabled")) label("Daily research covers all active goals.", 15);
        if (!answer.isEmpty()) {
            label(data.getString("kind").equals("report") ? "Activity" : "Model advice", 22);
            label(answer, 17).setTextIsSelectable(true);
        }
        draft = field("What do you want to work on?");
        draft.setText(keep);
        button("Propose goal", true, () -> send("propose", 0, draft.getText().toString()));
        if (data.getBoolean("chat"))
            button("Ask local model", false, () -> send("ask", 0, draft.getText().toString()));
        if (data.getBoolean("chat") && lab.getInt("kept") > 0)
            button("Ask with memory", false, () -> confirm("Use retained evidence?",
                    "Send your question and up to three matching findings to the PC model.",
                    "Ask", () -> send("ground", 0, draft.getText().toString())));
        button("Activity report", false, () -> send("report", 0, ""));
        button("Refresh", false, () -> send("list", 0, ""));
        button("Disconnect", false, () -> { password.setText(""); login(); });
        JSONArray goals = data.getJSONArray("goals");
        label("Open goals · " + goals.length(), 22);
        if (goals.length() == 0) label("Propose a goal above to review it here.", 16);
        for (int i=0; i<goals.length(); i++) {
            JSONObject g = goals.getJSONObject(i);
            long id = g.getLong("goal_id");
            String title = g.getString("title");
            boolean pending = g.getString("status").equals("PENDING");
            label(pending ? "Needs review" : "Active", 15).setTextColor(TEAL);
            label(title, 19);
            if (pending) {
                button("Approve", true, () -> review("Approve", id, title));
                button("Reject", false, () -> review("Reject", id, title));
            } else button("Complete", false, () -> review("Complete", id, title));
        }
    }

    private void send(String op, long id, String text) {
        boolean question = op.equals("ask") || op.equals("ground");
        if ((question || op.equals("propose") || op.equals("recall")) &&
                (text.trim().isEmpty() || text.codePointCount(0, text.length()) > (question ? 2000 : 240))) {
            status.setText("Enter up to 240 characters for a goal or 2,000 for advice.");
            return;
        }
        busy = true;
        String auth = "Bearer " + password.getText();
        String keep = draft != null && (op.equals("recall") || op.equals("report")) ? draft.getText().toString() : "";
        status.setText("Waiting for your PC…");
        scroll.scrollTo(0,0);
        if (draft != null) draft.setEnabled(false);
        password.setEnabled(false);
        worker.execute(() -> {
            HttpsURLConnection c = null;
            try {
                JSONObject request = new JSONObject().put("op", op).put("text", text);
                if (op.equals("enable")) request.put("generation", id).put("confirm", true);
                else if (id > 0 || op.equals("pause")) request.put("id", id).put("confirm", true);
                c = (HttpsURLConnection)new URL("https://127.0.0.1:18763/v1").openConnection(Proxy.NO_PROXY);
                c.setSSLSocketFactory(tls);
                c.setInstanceFollowRedirects(false);
                c.setConnectTimeout(5000);
                c.setReadTimeout(55000);
                c.setRequestMethod("POST");
                c.setRequestProperty("Authorization", auth);
                c.setRequestProperty("Content-Type", "application/json");
                c.setDoOutput(true);
                byte[] bytes = request.toString().getBytes(UTF_8);
                c.setFixedLengthStreamingMode(bytes.length);
                try (OutputStream out = c.getOutputStream()) { out.write(bytes); }
                int code = c.getResponseCode();
                if (code != 200) {
                    fail(code == 403 ? "Session denied. Check the password." :
                            "Request declined. Refresh and check the goal limit or model.");
                    return;
                }
                ByteArrayOutputStream body = new ByteArrayOutputStream();
                try (InputStream in = c.getInputStream()) {
                    byte[] buf = new byte[4096];
                    int n;
                    while ((n = in.read(buf)) != -1) {
                        if (body.size()+n > 512000) throw new IOException();
                        body.write(buf,0,n);
                    }
                }
                JSONObject result = new JSONObject(body.toString("UTF-8"));
                runOnUiThread(() -> {
                    if (isDestroyed()) return;
                    busy = false;
                    try { show(result, keep); } catch (JSONException e) { login(); }
                });
            } catch (Exception e) { fail("Check USB, certificate and PC service. Refresh before retrying."); }
            finally { if (c != null) c.disconnect(); }
        });
    }

    private void fail(String message) {
        runOnUiThread(() -> {
            busy = false;
            password.setEnabled(true);
            if (draft != null) draft.setEnabled(true);
            status.setText(message);
        });
    }

    @Override protected void onDestroy() {
        worker.shutdownNow();
        super.onDestroy();
    }
}
