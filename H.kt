package cn.hhxxll.jzj.banka
import android.util.Base64
import org.json.JSONObject
import android.content.Context
import android.content.pm.PackageInfo
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import android.os.Build
import okhttp3.HttpUrl.Companion.toHttpUrlOrNull
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
object Android {
    /**
     * 网络类型：流量返回 "0"，WiFi 返回 "1"，其他 "-1"，无网络 "none"
     */
    fun getNetType(ctx: Context): String {
        val cm = ctx.getSystemService(Context.CONNECTIVITY_SERVICE) as ConnectivityManager
        val network = cm.activeNetwork ?: return "none"
        val cap = cm.getNetworkCapabilities(network) ?: return "none"
        return when {
            cap.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) -> "1"
            cap.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR) -> "0"
            else -> "-1"
        }
    }

    /**
     * 获取 long 版本号
     */
    fun getVersionCode(ctx: Context): Long {
        val pkgInfo: PackageInfo = ctx.packageManager.getPackageInfo(ctx.packageName, 0)
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            pkgInfo.longVersionCode
        } else {
            @Suppress("DEPRECATION")
            pkgInfo.versionCode.toLong()
        }
    }
}

object Http {
    // 全局唯一客户端，统一配置超时
    val client: OkHttpClient = OkHttpClient.Builder()
        .connectTimeout(10, java.util.concurrent.TimeUnit.SECONDS)
        .readTimeout(10, java.util.concurrent.TimeUnit.SECONDS)
        .build()

    fun post(url: String, headers: okhttp3.Headers, json: String): String {
        return try {
            val body = json.toRequestBody("application/json".toMediaType())
            val req = Request.Builder()
                .url(url)
                .headers(headers)
                .post(body)
                .build()
            client.newCall(req).execute().use {
                it.body?.string() ?: ""
            }
        } catch (e: Exception) {
            e.printStackTrace()
            ""
        }
    }

    fun post(url: String, json: String): String {
        return try {
            val body = json.toRequestBody("application/json".toMediaType())
            val req = Request.Builder()
                .url(url)
                .post(body)
                .build()
            client.newCall(req).execute().use {
                it.body?.string() ?: ""
            }
        } catch (e: Exception) {
            val errMsg = e.stackTraceToString()
            e.printStackTrace()
            ""
        }
    }

    fun get(url: String): String {
        return try {
            val req = Request.Builder()
                .url(url)
                .get()
                .build()
            client.newCall(req).execute().use {
                it.body?.string() ?: ""
            }
        } catch (e: Exception) {
            e.printStackTrace()
            ""
        }
    }

    fun get(url: String, headers: okhttp3.Headers): String {
        return try {
            val req = Request.Builder()
                .url(url)
                .headers(headers)
                .get()
                .build()
            client.newCall(req).execute().use {
                it.body?.string() ?: ""
            }
        } catch (e: Exception) {
            e.printStackTrace()
            ""
        }
    }
}

object jzj {
    private fun buildTargetUrl(httpurl: String, ctx: String): String {
        val parsed = httpurl.toHttpUrlOrNull() ?: return httpurl
        return if (parsed.host == "jzj.hhxxll.cn") {
            if (ctx == "0") httpurl
            else "http://jzjj.hhxxll.cn${parsed.encodedPath}"
        } else {
            httpurl
        }
    }

    fun post(httpurl: String, json: String, ctx: String): String {
        return try {
            val url = buildTargetUrl(httpurl, ctx)
            val body = json.toRequestBody("application/json".toMediaType())
            val req = Request.Builder()
                .url(url)
                .post(body)
                .build()
            Http.client.newCall(req).execute().use {
                it.body?.string() ?: ""
            }
        } catch (e: Exception) {
            e.printStackTrace()
            ""
        }
    }

    fun get(httpurl: String, ctx: String): String {
        return try {
            val url = buildTargetUrl(httpurl, ctx)
            val req = Request.Builder()
                .url(url)
                .get()
                .build()
            Http.client.newCall(req).execute().use {
                it.body?.string() ?: ""
            }
        } catch (e: Exception) {
            e.printStackTrace()
            ""
        }
    }

    fun config(gh: String, version: String, ctx: String): JSONObject {
        return try {
            val jsonStr = """{"gh":"$gh","version":"$version"}"""
            val resp = post("http://jzj.hhxxll.cn:5000/config", jsonStr, ctx)
            JSONObject(resp)
        } catch (e: Exception) {
            e.printStackTrace()
            JSONObject()
        }
    }

    /**
     * 健之佳UserGuid专用编码：把base64的=替换成-
     */
    fun bbase64(json: String): String {
        val b64 = java.util.Base64.getEncoder().encodeToString(json.toByteArray())
        return b64.replace("=", "-")
    }

    /**
     * 健之佳UserGuid专用解码：先把-换回=，再base64解码
     */
    fun jbase64(raw: String): String {
        val fix = raw.replace("-", "=")
        return String(java.util.Base64.getDecoder().decode(fix))
    }

}
