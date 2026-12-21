package cn.tiamix.xdownloader

import android.Manifest
import android.app.DownloadManager
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.view.KeyEvent
import android.webkit.JavascriptInterface
import android.webkit.URLUtil
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Toast
import androidx.activity.enableEdgeToEdge
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import org.json.JSONObject

class MainActivity : AppCompatActivity() {

    companion object {
        const val START_URL = "https://x.tiamix.cn/"
        const val BRIDGE_NAME = "AndroidBridge"
        const val PERMISSION_REQUEST_CODE = 1001
    }

    private lateinit var webView: WebView
    private var pageReady = false
    private var pendingSharedText: String? = null
    private var pendingDownloadUrl: String? = null
    private var pendingDownloadName: String? = null

    // JS Bridge：网页通过 window.AndroidBridge 调用原生能力
    private inner class WebBridge {
        @JavascriptInterface
        fun download(url: String, filename: String) {
            runOnUiThread { startDownload(url, filename) }
        }

        @JavascriptInterface
        fun toast(message: String) {
            runOnUiThread {
                Toast.makeText(this@MainActivity, message, Toast.LENGTH_SHORT).show()
            }
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContentView(R.layout.activity_main)
        ViewCompat.setOnApplyWindowInsetsListener(findViewById(R.id.main)) { v, insets ->
            val systemBars = insets.getInsets(WindowInsetsCompat.Type.systemBars())
            v.setPadding(systemBars.left, systemBars.top, systemBars.right, systemBars.bottom)
            insets
        }

        webView = findViewById(R.id.webview)
        setupWebView()
        webView.loadUrl(START_URL)
        // 冷启动也可能带分享内容
        handleIntent(intent)
    }

    private fun setupWebView() {
        webView.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            useWideViewPort = true
            loadWithOverviewMode = true
            // 网页据此识别 App 环境，同时保留默认 UA 的兼容性
            userAgentString = "$userAgentString XDownloaderApp/1.0"
        }
        // 与网页暗色背景一致，避免加载时白屏闪烁
        webView.setBackgroundColor(Color.rgb(15, 17, 23))
        webView.addJavascriptInterface(WebBridge(), BRIDGE_NAME)

        webView.webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                val url = request.url.toString()
                // http(s) 留在应用内，其他 scheme（tel: mailto: 等）交给系统
                if (url.startsWith("http://") || url.startsWith("https://")) return false
                return try {
                    startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)))
                    true
                } catch (_: Exception) {
                    true
                }
            }

            override fun onPageFinished(view: WebView, url: String) {
                pageReady = true
                pendingSharedText?.let {
                    pendingSharedText = null
                    dispatchSharedToPage(it)
                }
            }
        }

        // 兜底：中转模式（/api/download）返回 mp4 附件时由 DownloadListener 接管
        webView.setDownloadListener { url, _, contentDisposition, mimeType, _ ->
            when {
                url.startsWith("blob:") -> Toast.makeText(
                    this, "页面脚本下载通道不可用，请更新网页或改用中转模式", Toast.LENGTH_LONG
                ).show()
                url.startsWith("data:") -> return@setDownloadListener
                else -> {
                    val name = URLUtil.guessFileName(url, contentDisposition, mimeType)
                    startDownload(url, name)
                }
            }
        }
    }

    // ===== 分享接收 =====

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        handleIntent(intent)
    }

    private fun handleIntent(intent: Intent?) {
        if (intent == null) return
        val text = when (intent.action) {
            Intent.ACTION_SEND -> intent.getStringExtra(Intent.EXTRA_TEXT)
            Intent.ACTION_VIEW -> intent.data?.toString()
            else -> null
        } ?: return
        if (text.isBlank()) return
        if (pageReady) dispatchSharedToPage(text) else pendingSharedText = text
    }

    private fun dispatchSharedToPage(text: String) {
        // 网页侧只填入不自动解析，与浏览器端行为一致。
        // 若页面是旧缓存（无 __handleSharedUrl），降级为带参数重载，走网页端分享参数逻辑
        webView.evaluateJavascript(
            "if (window.__handleSharedUrl) window.__handleSharedUrl(${JSONObject.quote(text)}); " +
                "!!window.__handleSharedUrl",
        ) { hasHandler ->
            if (hasHandler != "true") {
                val encoded = Uri.encode(text)
                webView.loadUrl("$START_URL?url=$encoded")
            }
        }
    }

    // ===== 原生下载（系统 DownloadManager，自带通知栏进度） =====

    private fun startDownload(url: String, filename: String) {
        // API 29 以下需要先申请存储权限
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.Q &&
            ContextCompat.checkSelfPermission(this, Manifest.permission.WRITE_EXTERNAL_STORAGE)
            != PackageManager.PERMISSION_GRANTED
        ) {
            pendingDownloadUrl = url
            pendingDownloadName = filename
            ActivityCompat.requestPermissions(
                this,
                arrayOf(Manifest.permission.WRITE_EXTERNAL_STORAGE),
                PERMISSION_REQUEST_CODE
            )
            return
        }
        enqueueDownload(url, filename)
    }

    override fun onRequestPermissionsResult(
        requestCode: Int,
        permissions: Array<out String>,
        grantResults: IntArray
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode != PERMISSION_REQUEST_CODE) return
        val granted = grantResults.isNotEmpty() && grantResults[0] == PackageManager.PERMISSION_GRANTED
        val url = pendingDownloadUrl
        val name = pendingDownloadName
        pendingDownloadUrl = null
        pendingDownloadName = null
        if (granted && url != null && name != null) {
            enqueueDownload(url, name)
        } else {
            Toast.makeText(this, "未授予存储权限，下载已取消", Toast.LENGTH_SHORT).show()
        }
    }

    private fun enqueueDownload(url: String, rawName: String) {
        val filename = sanitizeFilename(rawName)
        try {
            // 注意：不设置 Referer —— twimg CDN 会 403 带外部站点 Referer 的请求
            val request = DownloadManager.Request(Uri.parse(url))
                .setTitle(filename)
                .setDescription("X Downloader")
                .setMimeType("video/mp4")
                .setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
                .setDestinationInExternalPublicDir(Environment.DIRECTORY_MOVIES, filename)
            val dm = getSystemService(Context.DOWNLOAD_SERVICE) as DownloadManager
            dm.enqueue(request)
            Toast.makeText(this, "已开始下载：$filename", Toast.LENGTH_SHORT).show()
        } catch (e: Exception) {
            Toast.makeText(this, "下载失败：${e.message}", Toast.LENGTH_SHORT).show()
        }
    }

    private fun sanitizeFilename(name: String): String {
        var n = name.replace(Regex("[\\\\/:*?\"<>|]"), "_").trim()
        if (n.isEmpty()) n = "video.mp4"
        if (!n.endsWith(".mp4")) n += ".mp4"
        return n
    }

    // ===== 返回键：WebView 先退历史 =====

    override fun onKeyDown(keyCode: Int, event: KeyEvent?): Boolean {
        if (keyCode == KeyEvent.KEYCODE_BACK && webView.canGoBack()) {
            webView.goBack()
            return true
        }
        return super.onKeyDown(keyCode, event)
    }
}
