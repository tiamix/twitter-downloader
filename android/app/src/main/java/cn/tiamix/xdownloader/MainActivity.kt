package cn.tiamix.xdownloader

import android.Manifest
import android.app.DownloadManager
import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.BitmapFactory
import android.graphics.Typeface
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.view.Gravity
import android.view.View
import android.view.inputmethod.EditorInfo
import android.widget.Button
import android.widget.EditText
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import com.google.android.material.bottomsheet.BottomSheetDialog
import com.google.android.material.materialswitch.MaterialSwitch
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder

class MainActivity : AppCompatActivity() {

    companion object {
        const val BASE_URL = "https://x.tiamix.cn"
        const val PREFS_NAME = "settings"
        const val PERMISSION_REQUEST_CODE = 1001

        // 与网页端 TWEET_URL_RE 一致
        val TWEET_URL_RE = Regex(
            "(?:https?://)?(?:www\\.)?(?:twitter\\.com|x\\.com)/[^\\s]*/status(?:es)?/\\d+",
            RegexOption.IGNORE_CASE
        )
    }

    private lateinit var input: EditText
    private lateinit var parseBtn: Button
    private lateinit var statusView: TextView
    private lateinit var resultCard: LinearLayout
    private lateinit var thumbView: ImageView
    private lateinit var metaText: TextView
    private lateinit var metaSub: TextView
    private lateinit var variantsBox: LinearLayout

    private var pendingDownloadUrl: String? = null
    private var pendingDownloadName: String? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)

        input = findViewById(R.id.url_input)
        parseBtn = findViewById(R.id.parse_btn)
        statusView = findViewById(R.id.status)
        resultCard = findViewById(R.id.result_card)
        thumbView = findViewById(R.id.thumb)
        metaText = findViewById(R.id.meta_text)
        metaSub = findViewById(R.id.meta_sub)
        variantsBox = findViewById(R.id.variants)

        findViewById<Button>(R.id.clear_btn).setOnClickListener { clearInput() }
        parseBtn.setOnClickListener { parse() }
        findViewById<Button>(R.id.settings_btn).setOnClickListener { showSettings() }
        input.setOnEditorActionListener { _, actionId, _ ->
            if (actionId == EditorInfo.IME_ACTION_GO) { parse(); true } else false
        }

        handleIntent(intent)
    }

    // ===== 分享接收：冷启动 + 运行中 =====

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        handleIntent(intent)
    }

    private fun handleIntent(intent: Intent?) {
        val text = when (intent?.action) {
            Intent.ACTION_SEND -> intent.getStringExtra(Intent.EXTRA_TEXT)
            Intent.ACTION_VIEW -> intent.data?.toString()
            else -> null
        } ?: return
        if (text.isBlank()) return
        val m = TWEET_URL_RE.find(text) ?: run {
            setStatus("分享内容中没有找到推文链接", true)
            return
        }
        if (input.text.toString().trim() == m.value) return
        input.setText(m.value)
        setStatus("已从分享填入链接，点击「解析」开始")
    }

    // ===== 输入与状态 =====

    private fun clearInput() {
        input.setText("")
        setStatus("")
        input.requestFocus()
    }

    private fun setStatus(msg: String, isError: Boolean = false) {
        statusView.text = msg
        statusView.setTextColor(
            ContextCompat.getColor(this, if (isError) R.color.error else R.color.text_muted)
        )
    }

    private fun dp(v: Int): Int = (v * resources.displayMetrics.density).toInt()

    // ===== 解析（与网页端共用同一个 /api/parse 接口） =====

    private fun parse() {
        val tweetUrl = input.text.toString().trim()
        if (tweetUrl.isEmpty()) { setStatus("请输入推文链接", true); return }

        parseBtn.isEnabled = false
        setStatus("解析中…")
        Thread {
            var statusText = "解析失败"
            var isErr = true
            var data: JSONObject? = null
            try {
                val conn = URL("$BASE_URL/api/parse").openConnection() as HttpURLConnection
                conn.requestMethod = "POST"
                conn.connectTimeout = 15000
                conn.readTimeout = 20000
                conn.doOutput = true
                conn.setRequestProperty("Content-Type", "application/json")

                val prefs = getSharedPreferences(PREFS_NAME, MODE_PRIVATE)
                val at = prefs.getString("auth_token", null)
                val c0 = prefs.getString("ct0", null)
                if (!at.isNullOrEmpty() && !c0.isNullOrEmpty()) {
                    conn.setRequestProperty("x-auth-token", at)
                    conn.setRequestProperty("x-ct0", c0)
                }

                conn.outputStream.use {
                    it.write(JSONObject().put("url", tweetUrl).toString().toByteArray(Charsets.UTF_8))
                }
                val code = conn.responseCode
                val body = (if (code in 200..299) conn.inputStream else conn.errorStream)
                    ?.bufferedReader()?.use { r -> r.readText() } ?: ""
                val json = JSONObject(body)
                if (code in 200..299) {
                    isErr = false
                    statusText = "解析成功 ✓"
                    data = json
                } else {
                    statusText = json.optString("error", "解析失败（HTTP $code）")
                }
            } catch (e: Exception) {
                statusText = "请求失败：" + (e.message ?: e.javaClass.simpleName)
            }
            val result = data
            val finalText = statusText
            val finalErr = isErr
            runOnUiThread {
                parseBtn.isEnabled = true
                setStatus(finalText, finalErr)
                if (result != null) render(result)
            }
        }.start()
    }

    // ===== 结果渲染 =====

    private fun render(data: JSONObject) {
        val thumbUrl = data.optString("thumbnail", "")
        if (thumbUrl.isNotEmpty()) {
            thumbView.visibility = View.VISIBLE
            loadThumb(thumbUrl)
        } else {
            thumbView.visibility = View.GONE
        }

        metaText.text = data.optString("text", "")

        val sn = data.optString("screen_name", "")
        val un = data.optString("user_name", "")
        val durRaw = if (data.has("duration_sec") && !data.isNull("duration_sec"))
            fmtDuration(data.getLong("duration_sec")) else ""
        metaSub.text = listOfNotNull(
            sn.takeIf { it.isNotEmpty() }?.let { "@$it" },
            un.takeIf { it.isNotEmpty() },
            durRaw.takeIf { it.isNotEmpty() }?.let { "时长 $it" }
        ).joinToString(" · ")

        variantsBox.removeAllViews()
        val variants: JSONArray = data.optJSONArray("variants") ?: JSONArray()
        val tweetId = data.optString("tweet_id", "")
        val nameBase = sn.ifEmpty { tweetId }
        for (i in 0 until variants.length()) {
            val v = variants.getJSONObject(i)
            variantsBox.addView(buildVariantRow(v, i, nameBase, tweetId))
        }
        resultCard.visibility = View.VISIBLE
    }

    private fun fmtDuration(sec: Long): String {
        val m = sec / 60
        val s = sec % 60
        return "$m:${s.toString().padStart(2, '0')}"
    }

    private fun loadThumb(url: String) {
        Thread {
            try {
                val conn = URL(url).openConnection() as HttpURLConnection
                conn.connectTimeout = 10000
                conn.readTimeout = 10000
                val bmp = BitmapFactory.decodeStream(conn.inputStream)
                runOnUiThread {
                    if (!isFinishing && bmp != null) thumbView.setImageBitmap(bmp)
                }
            } catch (_: Exception) {
                runOnUiThread { thumbView.visibility = View.GONE }
            }
        }.start()
    }

    private fun buildVariantRow(v: JSONObject, index: Int, nameBase: String, tweetId: String): View {
        val row = layoutInflater.inflate(R.layout.variant_row, variantsBox, false)
        val label = row.findViewById<TextView>(R.id.variant_label)
        val urlView = row.findViewById<TextView>(R.id.variant_url)
        label.text = v.getString("label") + if (index == 0) "（推荐）" else ""
        label.setTypeface(null, if (index == 0) Typeface.BOLD else Typeface.NORMAL)
        val vurl = v.getString("url")
        urlView.text = vurl

        row.findViewById<Button>(R.id.copy_btn).setOnClickListener {
            // 无标签页概念，等价行为：拉起系统浏览器打开 twimg 直链
            try {
                startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(vurl)))
            } catch (e: ActivityNotFoundException) {
                Toast.makeText(this, "未找到可用的浏览器", Toast.LENGTH_SHORT).show()
            }
        }

        row.findViewById<Button>(R.id.dl_btn).setOnClickListener {
            val quality = v.getString("label").split(" ")[0]
            val base = "${nameBase}_${tweetId}_$quality"
            val prefs = getSharedPreferences(PREFS_NAME, MODE_PRIVATE)
            val useRelay = prefs.getString("use_relay", "0") == "1"
            if (useRelay) {
                val enc = URLEncoder.encode(vurl, "UTF-8")
                val encName = URLEncoder.encode("$base.mp4", "UTF-8")
                startDownload("$BASE_URL/api/download?url=$enc&filename=$encName", "$base.mp4")
            } else {
                startDownload(vurl, "$base.mp4")
            }
            setStatus("已交给系统下载：$base.mp4")
        }
        return row
    }

    // ===== 设置（底部抽屉：Cookie + 中转开关） =====

    private fun showSettings() {
        val dialog = BottomSheetDialog(this)
        val view = layoutInflater.inflate(R.layout.dialog_settings, null)
        val etAt = view.findViewById<EditText>(R.id.auth_token_input)
        val etCt0 = view.findViewById<EditText>(R.id.ct0_input)
        val relay = view.findViewById<MaterialSwitch>(R.id.use_relay)

        val prefs = getSharedPreferences(PREFS_NAME, MODE_PRIVATE)
        etAt.setText(prefs.getString("auth_token", ""))
        etCt0.setText(prefs.getString("ct0", ""))
        relay.isChecked = prefs.getString("use_relay", "0") == "1"

        view.findViewById<Button>(R.id.save_btn).setOnClickListener {
            var at = etAt.text.toString().replace(Regex("[\\s\"'`]"), "")
            var c0 = etCt0.text.toString().replace(Regex("[\\s\"'`]"), "")
            if (at.isEmpty() || c0.isEmpty()) {
                Toast.makeText(this, "auth_token 和 ct0 都需要填写", Toast.LENGTH_SHORT).show()
                return@setOnClickListener
            }
            // 纠错：两项填反（auth_token 为 40 位、ct0 更长），按长度自动纠正
            var swapped = false
            if (at.length > c0.length) { val t = at; at = c0; c0 = t; swapped = true }
            if (!Regex("^[0-9a-fA-F]+$").matches(at) || at.length < 32) {
                Toast.makeText(this, "auth_token 格式不对（应为 40 位左右的无符号十六进制串）", Toast.LENGTH_LONG).show()
                return@setOnClickListener
            }
            prefs.edit().putString("auth_token", at).putString("ct0", c0).apply()
            Toast.makeText(
                this,
                if (swapped) "已保存（检测到两项填反，已自动纠正）" else "已保存",
                Toast.LENGTH_SHORT
            ).show()
            dialog.dismiss()
        }

        view.findViewById<Button>(R.id.clear_cookie_btn).setOnClickListener {
            prefs.edit().remove("auth_token").remove("ct0").apply()
            etAt.setText("")
            etCt0.setText("")
            Toast.makeText(this, "Cookie 已清空", Toast.LENGTH_SHORT).show()
        }

        relay.setOnCheckedChangeListener { _, checked ->
            prefs.edit().putString("use_relay", if (checked) "1" else "0").apply()
        }

        dialog.setContentView(view)
        dialog.show()
    }

    // ===== 原生下载（系统 DownloadManager） =====

    private fun startDownload(url: String, filename: String) {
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
            // 注意：直连 twimg 时不设置 Referer —— CDN 会 403 带外部站点 Referer 的请求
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
}
