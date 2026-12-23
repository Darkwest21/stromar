package cz.stromar

import android.app.Activity
import android.app.DownloadManager
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.view.HapticFeedbackConstants
import android.view.View
import android.view.WindowInsets
import android.webkit.JavascriptInterface
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.FrameLayout
import androidx.webkit.WebViewAssetLoader
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

class MainActivity : Activity() {
    private lateinit var web: WebView
    private lateinit var root: FrameLayout
    @Volatile private var lastInstall = 0L

    inner class Bridge {
        /* aktualizace uvnitř appky (viz WebUpdate.kt) */
        @JavascriptInterface
        fun webUpdate(n: Int) {
            WebUpdate.update(this@MainActivity, n, { t -> jsMsg(t) },
                { runOnUiThread { web.evaluateJavascript("window.pocApk&&pocApk()", null) } },
                { runOnUiThread { web.clearCache(true); loadWeb() } })
        }

        @JavascriptInterface
        fun webOk() = WebUpdate.ok(this@MainActivity)

        @JavascriptInterface
        fun version(): Int = WebUpdate.version(this@MainActivity)

        /* záložní kontrola verze bez GitHub API (to má limit dotazů): číslo je v přesměrování */
        @JavascriptInterface
        fun latest() {
            Thread {
                var n = 0
                var con: HttpURLConnection? = null
                try {
                    con = URL("https://github.com/Darkwest21/stromar/releases/latest").openConnection() as HttpURLConnection
                    con.instanceFollowRedirects = false
                    con.connectTimeout = 8000
                    con.readTimeout = 8000
                    n = Regex("apk-(\\d+)").find(con.getHeaderField("Location") ?: "")?.groupValues?.get(1)?.toIntOrNull() ?: 0
                } catch (e: Exception) { Log.add(this@MainActivity, "verze: " + e) } finally { con?.disconnect() }
                js("window.pocTag&&pocTag($n)")
            }.start()
        }

        @JavascriptInterface
        fun tap() { runOnUiThread { web.performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY) } }

        @JavascriptInterface
        fun bars(bg: String, light: Boolean) { runOnUiThread { paintBars(bg, light) } }

        @JavascriptInterface
        fun nativeLog(): String = Log.get(this@MainActivity)

        @JavascriptInterface
        fun copy(t: String) {
            runOnUiThread { getSystemService(ClipboardManager::class.java)?.setPrimaryClip(ClipData.newPlainText("Stromář", t)) }
        }

        @JavascriptInterface
        fun openDownloads() { runOnUiThread { this@MainActivity.openDownloads() } }

        @JavascriptInterface
        fun installUpdate(url: String) {
            if (!url.startsWith("https://github.com/Darkwest21/stromar/")) return
            // pojistka: opakované klepnutí do 30 s jen znovu otevře Stažené
            val now = System.currentTimeMillis()
            if (now - lastInstall < 30_000) { runOnUiThread { this@MainActivity.openDownloads() }; return }
            lastInstall = now
            runOnUiThread {
                if (!dmDownload(url)) try {
                    startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)))
                    jsMsg("Stahuje se v prohlížeči. Pak soubor otevři a dej Aktualizovat. Body a nastavení zůstanou.")
                } catch (e: Exception) { jsMsg("Nepodařilo se otevřít prohlížeč.") }
            }
        }
    }

    private fun paintBars(bg: String, light: Boolean) {
        val col = try { android.graphics.Color.parseColor(bg) } catch (e: Exception) { return }
        root.setBackgroundColor(col)
        web.setBackgroundColor(col)
        @Suppress("DEPRECATION")
        window.statusBarColor = col
        @Suppress("DEPRECATION")
        window.navigationBarColor = col
        @Suppress("DEPRECATION")
        window.decorView.systemUiVisibility = if (light) View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR or View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR else 0
    }

    private fun js(code: String) { runOnUiThread { web.evaluateJavascript(code, null) } }
    private fun jsMsg(t: String) = js("window.pocUpd&&pocUpd(" + JSONObject.quote(t) + ")")

    /* Aktualizace bez oprávnění instalovat: stáhne systémový DownloadManager do Stažených,
       instalaci spustí uživatel klepnutím na oznámení o stažení (instaluje systém, ne Stromář).
       Nová verze při prvním spuštění stažený soubor sama smaže (je to její vlastní stažení). */
    private fun myVersion(): Long = UpdateFile.version(this)

    private fun dmDownload(url: String): Boolean {
        return try {
            val dm = getSystemService(DownloadManager::class.java) ?: return false
            val pr = getSharedPreferences("upd", MODE_PRIVATE)
            val old = pr.getLong("id", -1L)
            val target = Regex("apk-(\\d+)").find(url)?.groupValues?.get(1)?.toLongOrNull() ?: (myVersion() + 1)
            if (old >= 0) {
                val st = dlStatus(dm, old)
                // stejná verze už se stahuje nebo je stažená: nic nemazat, jen ji znovu nabídnout
                val whole = st == DownloadManager.STATUS_SUCCESSFUL && UpdateFile.exists(dm, old)
                if (pr.getLong("target", -1L) == target && (whole || st == DownloadManager.STATUS_RUNNING || st == DownloadManager.STATUS_PENDING || st == DownloadManager.STATUS_PAUSED)) {
                    Log.add(this, "aktualizace: verze $target už je stažená/stahuje se (stav $st), nestahuji znovu")
                    if (whole) downloaded() else Thread { watch(dm, old) }.start()
                    return true
                }
                Log.add(this, "aktualizace: mažu staré stažení id $old (stav $st)")
                try { dm.remove(old) } catch (e: Exception) { }
            }
            val req = DownloadManager.Request(Uri.parse(url))
                .setTitle("Stromář – aktualizace (verze $target)")
                .setDescription("Klepni a dej Instalovat / Aktualizovat")
                .setMimeType("application/vnd.android.package-archive")
                .setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
                .setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, UpdateFile.NAME)
            val id = dm.enqueue(req)
            pr.edit().putLong("id", id).putLong("target", target).apply()
            Log.add(this, "aktualizace: stahuji verzi $target (id $id), mám ${myVersion()}")
            jsMsg("Stahuji novou verzi…")
            Thread { watch(dm, id) }.start()
            true
        } catch (e: Exception) { false }
    }

    private fun watch(dm: DownloadManager, id: Long) {
        val q = DownloadManager.Query().setFilterById(id)
        for (i in 0 until 600) {
            try {
                dm.query(q)?.use { c ->
                    if (!c.moveToFirst()) { jsMsg("Stahování bylo zrušeno."); return }
                    val st = c.getInt(c.getColumnIndexOrThrow(DownloadManager.COLUMN_STATUS))
                    val done = c.getLong(c.getColumnIndexOrThrow(DownloadManager.COLUMN_BYTES_DOWNLOADED_SO_FAR))
                    val tot = c.getLong(c.getColumnIndexOrThrow(DownloadManager.COLUMN_TOTAL_SIZE_BYTES))
                    when (st) {
                        DownloadManager.STATUS_SUCCESSFUL -> {
                            Log.add(this, "aktualizace: staženo (id $id)")
                            downloaded()
                            return
                        }
                        DownloadManager.STATUS_FAILED -> {
                            Log.add(this, "aktualizace: stažení selhalo, důvod " + c.getInt(c.getColumnIndexOrThrow(DownloadManager.COLUMN_REASON)))
                            jsMsg("Stažení se nepovedlo. Zkus to znovu."); return
                        }
                        else -> if (tot > 0) jsMsg("Stahuji novou verzi… " + (done * 100 / tot) + " %")
                    }
                }
            } catch (e: Exception) { }
            Thread.sleep(500)
        }
    }

    private fun dlStatus(dm: DownloadManager, id: Long): Int = try {
        dm.query(DownloadManager.Query().setFilterById(id))?.use { c ->
            if (c.moveToFirst()) c.getInt(c.getColumnIndexOrThrow(DownloadManager.COLUMN_STATUS)) else -1
        } ?: -1
    } catch (e: Exception) { -1 }

    /* Hotovo: otevře systémový seznam Stažených, kde uživatel klepne na soubor a nainstaluje ho. */
    private fun downloaded() {
        jsMsg("Staženo. Otevírám Stažené soubory: klepni na " + UpdateFile.NAME + " a dej Aktualizovat. (Nebo klepni na oznámení nahoře.) Soubor se smaže až po instalaci.")
        runOnUiThread { openDownloads() }
    }

    fun openDownloads() {
        try {
            startActivity(Intent(DownloadManager.ACTION_VIEW_DOWNLOADS).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        } catch (e: Exception) { Log.add(this, "aktualizace: nelze otevřít Stažené: " + e.message) }
    }

    /* stažený obsah, který do 20 s neohlásí, že běží, se zahodí a načte se ten z APK */
    private fun loadWeb() {
        WebUpdate.loading()
        web.loadUrl(START_URL)
        web.removeCallbacks(watchdog)
        web.postDelayed(watchdog, 20_000)
    }

    private val watchdog = Runnable { if (WebUpdate.broken(this)) { web.clearCache(true); web.loadUrl(START_URL) } }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        UpdateFile.cleanup(this)
        WebUpdate.start(this)
        web = WebView(this)
        web.settings.javaScriptEnabled = true
        web.settings.domStorageEnabled = true
        web.settings.textZoom = 100
        web.settings.mediaPlaybackRequiresUserGesture = false
        web.addJavascriptInterface(Bridge(), "StromarApp")
        val loader = WebViewAssetLoader.Builder()
            .addPathHandler("/assets/", WebUpdate.handler(applicationContext))
            .build()
        web.webViewClient = object : WebViewClient() {
            override fun shouldInterceptRequest(view: WebView, req: WebResourceRequest): WebResourceResponse? =
                loader.shouldInterceptRequest(req.url)

            override fun shouldOverrideUrlLoading(view: WebView, req: WebResourceRequest): Boolean {
                if (req.url.host == HOST) return false
                try { startActivity(Intent(Intent.ACTION_VIEW, req.url)) } catch (e: Exception) { }
                return true
            }
        }
        root = FrameLayout(this)
        root.addView(web, FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT))
        root.setOnApplyWindowInsetsListener { v, insets ->
            if (Build.VERSION.SDK_INT >= 30) {
                val b = insets.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout() or WindowInsets.Type.ime())
                v.setPadding(b.left, b.top, b.right, b.bottom)
            } else {
                @Suppress("DEPRECATION")
                v.setPadding(insets.systemWindowInsetLeft, insets.systemWindowInsetTop, insets.systemWindowInsetRight, insets.systemWindowInsetBottom)
            }
            insets
        }
        setContentView(root)
        paintBars("#171c19", false)
        if (Build.VERSION.SDK_INT >= 33) {
            onBackInvokedDispatcher.registerOnBackInvokedCallback(android.window.OnBackInvokedDispatcher.PRIORITY_DEFAULT) { doBack() }
        }
        loadWeb()
    }

    /* odchod z appky zastaví zvuk, po návratu se dá pustit dál */
    override fun onPause() {
        web.evaluateJavascript("window.pocPause&&pocPause()", null)
        web.onPause()
        super.onPause()
    }

    override fun onResume() {
        super.onResume()
        web.onResume()
    }

    private fun doBack() {
        web.evaluateJavascript("window.pocBack?pocBack():false") { r -> if (r != "true") moveTaskToBack(true) }
    }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() { doBack() }

    companion object {
        const val HOST = "appassets.androidplatform.net"
        const val START_URL = "https://appassets.androidplatform.net/assets/www/index.html"
    }
}
