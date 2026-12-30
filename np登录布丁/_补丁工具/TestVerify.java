import java.io.File;
import java.net.URL;
import java.net.URLClassLoader;

/**
 * 让 JVM 真正校验 jar 里的类字节码。
 * VerifyError 会在 Class.forName(..., true) 触发的链接阶段抛出。
 */
public class TestVerify {
    public static void main(String[] a) throws Exception {
        File jar = new File(a[0]);
        URLClassLoader cl = new URLClassLoader(
                new URL[]{jar.toURI().toURL()},
                TestVerify.class.getClassLoader());
        String[] names = {
            "com.inca.npclient.download.LauncherManager",
            "com.inca.npclient.system.LoginDialogForSplash"
        };
        boolean bad = false;
        for (String n : names) {
            try {
                Class<?> c = Class.forName(n, true, cl);
                System.out.println("[OK] " + n + "  方法数=" + c.getDeclaredMethods().length);
            } catch (java.lang.VerifyError e) {
                bad = true;
                System.out.println("[VERIFY-ERROR] " + n + " -> " + e.getMessage());
            } catch (Throwable t) {
                String msg = String.valueOf(t);
                if (msg.contains("VerifyError")) { bad = true; }
                System.out.println("[其他] " + n + " -> " + t.getClass().getName() + ": " + msg);
            }
        }
        System.out.println(bad ? "结果: 存在字节码校验错误" : "结果: 字节码校验通过");
    }
}
