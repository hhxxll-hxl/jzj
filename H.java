package cn.hhxxll.jzj;
import okhttp3.*;
import javax.imageio.ImageIO;
import java.awt.*;
import java.awt.datatransfer.Clipboard;
import java.awt.datatransfer.StringSelection;
import java.awt.event.InputEvent;
import java.awt.event.KeyEvent;
import java.awt.image.BufferedImage;
import java.io.File;
import java.io.IOException;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.stream.Collectors;

import static cn.hhxxll.jzj.H.*;

class Http{
    OkHttpClient client=new  OkHttpClient();
    /**
     * 发送get请求，无自定义请求头，参数1为url
     */
    public String get(String url){
        Request req=new Request.Builder()
                .url(url)
                .build();
        try ( Response res=client.newCall(req).execute()){
        if (res.body()==null){
            return "获取为空";}
        else {return res.body().string();}}
        catch (Exception e){
            return e.toString();}
    }

    /**
     * 发送get请求，自定义请求头，参数1为url,参数2为headers
     */
    public String get(String url, Headers headers){
        Request req=new Request.Builder()
                .url(url)
                .headers(headers)
                .build();
        try ( Response res=client.newCall(req).execute()){
            if (res.body()==null){
                return "获取为空";}
            else {return res.body().string();}}
        catch (Exception e){
            return e.toString();}
    }

    /**
     * 发送post请求，无自定义请求头，参数1为url,参数2为json文本(json格式，内置处理)
     */
    public String post(String url,String json){
        MediaType JSON=MediaType.get("application/json;charset=utf-8");
        RequestBody jsonBody=RequestBody.create(json,JSON);
        Request req=new Request.Builder()
                .url(url)
                .post(jsonBody)
                .build();
        try ( Response res=client.newCall(req).execute()){
            if (res.body()==null){
                return "获取为空";}
            else {
                return res.body().string();}}
        catch (Exception e){
            return e.toString();}
    }

    /**
     * 发送post请求，自定义请求头，参数1为url,参数2为自定义请求头，参数2为json文本(json格式，内置处理)
     */
    public String post(String url,Headers headers,String json){
        MediaType JSON=MediaType.get("application/json;charset=utf-8");
        RequestBody jsonBody=RequestBody.create(json,JSON);
        Request req=new Request.Builder()
                .url(url)
                .post(jsonBody)
                .headers(headers)
                .build();
        try ( Response res=client.newCall(req).execute()){
            if (res.body()==null){
                return "获取为空";}
            else {
                return res.body().string();}}
        catch (Exception e){
            return e.toString();}
    }

    /**
     * 发送post请求，自定义请求头，参数1为url,参数2为自定义请求头，参数2为FormBody
     */
    public String data(String url,Headers headers,FormBody form){
        Request req=new Request.Builder()
                .url(url)
                .post(form)
                .headers(headers)
                .build();
        try ( Response res=client.newCall(req).execute()){
            if (res.body()==null){
                return "获取为空";}
            else {
                return res.body().string();}}
        catch (Exception e){
            return e.toString();}
    }

    /**
     * 发送post请求，无自定义请求头，参数1为url,参数2为FormBody
     */
    public String data(String url,FormBody form){
        Request req=new Request.Builder()
                .url(url)
                .post(form)
                .build();
        try ( Response res=client.newCall(req).execute()){
            if (res.body()==null){
                return "获取为空";}
            else {
                return res.body().string();}}
        catch (Exception e){
            return e.toString();}
    }
}

class Jzj{
    static OkHttpClient client = new OkHttpClient();
    public static Map<String, String> config(String nameid){
        String url="http://pandian.jzj.cn/pandian/MDH00103/OP100015/index?userid="+nameid;
        Request request=new Request.Builder().url(url).build();
        try {
            Response getReq=client.newCall(request).execute();
            String nb= null;
            if (getReq.body() != null) {
                nb = getReq.body().string();}
            System.out.println(nb);
            String zmdb=H.re("var placepointname = '【(.*?)】",nb);
            String mz= H.re("】(.*?)\" readonly = \"true\"/>",nb);
            String bgz= H.re("<input type=\"hidden\" name=\"storageid\" value=\"(.*?)\" />",nb);
            String db= H.re("<input type=\"hidden\" name=\"placepointid\" value=\"(.*?)\" />",nb);
            String sthouseid = H.re("var sthouseid = '(.*?)';",nb);
            Map<String,String> map=new HashMap<>();
            map.put("zmdb",zmdb);
            map.put("mz",mz);
            map.put("bgz",bgz);
            map.put("db",db);
            map.put("nameid",nameid);
            map.put("sthouseid",sthouseid);
            System.out.println(map);
            return map;}
        catch (IOException e){
            e.printStackTrace();}
        return null;
    }
    /**
     * 判断角色,无需调用*/
    public static void dl() throws AWTException, InterruptedException {
        while (true) {
            double sS=shibie(980,724,1116,742,"C:\\Users\\huang\\Desktop\\config\\res/dl5.png");
            if (sS>0.8){
                sleep(200);
                click(1065,725);
                sleep(500);
                break;}
            else {
                sleep(500);}
            double sS1=shibie(981,703,1124,724,"C:\\Users\\huang\\Desktop\\config\\res/dl4.png");
            if (sS1>0.8){
                sleep(200);
                click(1044,711);
                sleep(500);
                break;}
            else {
                sleep(500);}
            double sS2=shibie(978,681,1119,703,"C:\\Users\\huang\\Desktop\\config\\res/dl3.png");
            if (sS2>0.8){
                sleep(200);
                click(1040,680);
                sleep(500);
                break;}
            else {
                sleep(500);}
            double sS3=shibie(979,748,1119,766,"C:\\Users\\huang\\Desktop\\config\\res/dl6.png");
            if (sS3>0.8){
                sleep(200);
                click(1076,753);
                sleep(500);
                break;}
            else {
                sleep(500);}}
    }

    /**
     * 健之佳登录到店长角色,参数1为工号,参数2为密码*/
    public static void jzjDL(String gh,String mm) throws IOException, AWTException, InterruptedException {
        winD();
        sleep(1000);
        kill("npserver.exe");
        sleep(2000);
        run("\"C:\\Users\\huang\\download\\npserver\\npserver.exe\"");
        Wshibie(968,423,1135,461,"C:\\Users\\huang\\Desktop\\config\\res/img1.png");
        sleep(1000);
        doubleClickLeft(1031,529);
        sleep(1000);
        typeText(gh);
        sleep(1000);
        enter();
        sleep(1000);
        typeText(mm);
        sleep(1000);
        enter();
        sleep(1000);
        click(1030,601);
        dl();
        Wshibie(978,587,1124,613,"C:\\Users\\huang\\Desktop\\config\\res/js1.png");
        sleep(100);
        enter();
        enter();
        enter();
        Wshibie(149,0,291,27,"C:\\Users\\huang\\Desktop\\config\\res/js2.png");
        sleep(2000);
    }

    public static void js27() throws InterruptedException, AWTException {
        click(1029,603);
        sleep(2000);
        Wshibie(979,683,1059,700,"C:\\Users\\huang\\Desktop\\config\\res\\js\\js27.png");
        sleep(1500);
        click(1027,688);
        sleep(1000);
    }

}

class H{
    /**
     * 将列表去掉重复的,传参为需要去重的列表*/
    public static <T> List<T> distinct(List<T> list) {
        return list.stream()
                .distinct()
                .toList();
    }
    /**
     * 正则查找,参数一是查找值(完全匹配),参数二是被查找对象*/
    public static String re(String Text ,String Path){
        Pattern pattern = Pattern.compile(Text, Pattern.DOTALL);
        Matcher matcher = pattern.matcher(Path);
        while (matcher.find()) {
            return matcher.group(1);}
        return null;
    }

    private static final double THRESHOLD = 0.80;
    private static final double C1 = 6.5025;
    private static final double C2 = 58.5225;
    private static final double SCALE = 1.25;

    /**
     * 截图识别：传入【物理坐标】左上角(x1,y1)、右下角(x2,y2)
     * 内部自动 /1.25 缩小为逻辑坐标进行截图
     * @param x1 物理左上角x
     * @param y1 物理左上角y
     * @param x2 物理右下角x
     * @param y2 物理右下角y
     * @param templatePath 模板图片路径
     * @return SSIM相似度，失败返回-1
     * @throws AWTException
     */
    public static double shibie(int x1, int y1, int x2, int y2, String templatePath) throws AWTException {
        // 物理坐标 除以1.25 缩小
        int logicX1 = (int) Math.round(x1 / SCALE);
        int logicY1 = (int) Math.round(y1 / SCALE);
        int logicX2 = (int) Math.round(x2 / SCALE);
        int logicY2 = (int) Math.round(y2 / SCALE);

        int w = logicX2 - logicX1;
        int h = logicY2 - logicY1;
        if(w <= 0 || h <= 0){
            return -1;
        }

        Robot robot = new Robot();
        BufferedImage fullScreen = robot.createScreenCapture(
                new Rectangle(Toolkit.getDefaultToolkit().getScreenSize())
        );
        BufferedImage cropImg = fullScreen.getSubimage(logicX1, logicY1, w, h);

        try {
            ImageIO.write(cropImg, "png", new File("crop_debug.png"));
        } catch (Exception e) {
            e.printStackTrace();
        }

        BufferedImage template;
        try {
            template = ImageIO.read(new File(templatePath));
        } catch (Exception e) {
            return -1;
        }

        if (cropImg.getWidth() != template.getWidth() || cropImg.getHeight() != template.getHeight()) {
            return -1;
        }

        return calcSSIM(cropImg, template);
    }

    private static double calcSSIM(BufferedImage imgA, BufferedImage imgB) {
        long sumA = 0, sumB = 0;
        long sumA2 = 0, sumB2 = 0;
        long sumAB = 0;
        int total = imgA.getWidth() * imgA.getHeight();

        for (int y = 0; y < imgA.getHeight(); y++) {
            for (int x = 0; x < imgA.getWidth(); x++) {
                int g1 = gray(imgA.getRGB(x, y));
                int g2 = gray(imgB.getRGB(x, y));
                sumA += g1;
                sumB += g2;
                sumA2 += (long) g1 * g1;
                sumB2 += (long) g2 * g2;
                sumAB += (long) g1 * g2;
            }
        }
        double meanA = (double) sumA / total;
        double meanB = (double) sumB / total;
        double varA = (double) sumA2 / total - meanA * meanA;
        double varB = (double) sumB2 / total - meanB * meanB;
        double covAB = (double) sumAB / total - meanA * meanB;

        double numerator = (2 * meanA * meanB + C1) * (2 * covAB + C2);
        double denominator = (meanA * meanA + meanB * meanB + C1) * (varA + varB + C2);
        return numerator / denominator;
    }

    private static int gray(int rgb) {
        int r = (rgb >> 16) & 0xff;
        int g = (rgb >> 8) & 0xff;
        int b = rgb & 0xff;
        return (int) (0.299 * r + 0.587 * g + 0.114 * b);
    }

    // 物理坐标 → 逻辑坐标（除以1.25）
    public static int[] phy2Logic(int phyX, int phyY) {
        int x = (int) Math.round(phyX / SCALE);
        int y = (int) Math.round(phyY / SCALE);
        return new int[]{x, y};
    }

    /**
     * 运行程序,参数1为被运行程序路径*/
    public static void run(String path) throws IOException {
        ProcessBuilder pb = new ProcessBuilder(path);
        // 可选：把输出重定向到null，避免缓冲区隐患
        pb.redirectOutput(ProcessBuilder.Redirect.DISCARD);
        pb.redirectError(ProcessBuilder.Redirect.DISCARD);
        pb.start();
        System.out.println("已经拉起exe，不再管它");
    }
    /**
     * 按名字杀死进程,强制杀死,参数1是需结束进程的名字*/
    public static void kill(String exeName) throws IOException {
        // /F 强制终止，/IM 按映像名
        new ProcessBuilder("taskkill", "/F", "/IM", exeName)
                .redirectOutput(ProcessBuilder.Redirect.DISCARD)
                .redirectError(ProcessBuilder.Redirect.DISCARD)
                .start();
    }
    private static Robot robot;

    static {
        try {
            robot = new Robot();
            robot.setAutoDelay(10);
        } catch (AWTException e) {
            throw new RuntimeException("初始化Robot失败", e);
        }
    }

    private static int scale(int val) {
        return (int) Math.round(val / SCALE);
    }

    public static void move(int x, int y) {
        int rx = scale(x);
        int ry = scale(y);
        robot.mouseMove(rx, ry);
    }
    /**
     * 模拟鼠标单机左键*/
    public static void click(int x, int y) {
        int rx = scale(x);
        int ry = scale(y);
        robot.mouseMove(rx, ry);
        robot.mousePress(InputEvent.BUTTON1_DOWN_MASK);
        robot.mouseRelease(InputEvent.BUTTON1_DOWN_MASK);
    }

    /**
     * 模拟鼠标双击左键*/
    public static void doubleClickLeft(int x, int y) {
        int rx = scale(x);
        int ry = scale(y);
        robot.mouseMove(rx, ry);
        robot.mousePress(InputEvent.BUTTON1_DOWN_MASK);
        robot.mouseRelease(InputEvent.BUTTON1_DOWN_MASK);
        robot.delay(50);
        robot.mousePress(InputEvent.BUTTON1_DOWN_MASK);
        robot.mouseRelease(InputEvent.BUTTON1_DOWN_MASK);
    }

    /**
     * 模拟鼠标单机右键*/
    public static void clickRight(int x, int y) {
        int rx = scale(x);
        int ry = scale(y);
        robot.mouseMove(rx, ry);
        robot.mousePress(InputEvent.BUTTON3_DOWN_MASK);
        robot.mouseRelease(InputEvent.BUTTON3_DOWN_MASK);
    }

    public static void pressLeft(int x, int y) {
        int rx = scale(x);
        int ry = scale(y);
        robot.mouseMove(rx, ry);
        robot.mousePress(InputEvent.BUTTON1_DOWN_MASK);
    }

    public static void releaseLeft() {
        robot.mouseRelease(InputEvent.BUTTON1_DOWN_MASK);
    }

    /**
     * 等待时间,参数1要等待的时间(毫秒)*/
    public static void sleep(int ms) {
        robot.delay(ms);
    }

    // ====================== 键盘输入 ======================
    /**
     * 单个按键（KeyEvent.VK_xxx）
     */
    public static void keyPress(int keyCode) {
        robot.keyPress(keyCode);
        robot.keyRelease(keyCode);
    }

    /**
     * 英文/数字字符串逐字敲击（只适合英文数字）
     */
    public static void typeText(String s) throws AWTException {
        for (char c : s.toCharArray()) {
            boolean shift = false;
            int code;
            if (Character.isUpperCase(c)) {
                shift = true;
                code = getVK(Character.toLowerCase(c));
            } else {
                code = getVK(c);
            }
            if (code == -1) {
                continue;
            }
            if (shift) robot.keyPress(KeyEvent.VK_SHIFT);
            robot.keyPress(code);
            robot.keyRelease(code);
            if (shift) robot.keyRelease(KeyEvent.VK_SHIFT);
            robot.delay(40);
        }
    }

    // 这个就是缺失的 getVK 方法，必须放在同一个class里
    private static int getVK(char c) {
        return switch (c) {
            case 'a' -> KeyEvent.VK_A;
            case 'b' -> KeyEvent.VK_B;
            case 'c' -> KeyEvent.VK_C;
            case 'd' -> KeyEvent.VK_D;
            case 'e' -> KeyEvent.VK_E;
            case 'f' -> KeyEvent.VK_F;
            case 'g' -> KeyEvent.VK_G;
            case 'h' -> KeyEvent.VK_H;
            case 'i' -> KeyEvent.VK_I;
            case 'j' -> KeyEvent.VK_J;
            case 'k' -> KeyEvent.VK_K;
            case 'l' -> KeyEvent.VK_L;
            case 'm' -> KeyEvent.VK_M;
            case 'n' -> KeyEvent.VK_N;
            case 'o' -> KeyEvent.VK_O;
            case 'p' -> KeyEvent.VK_P;
            case 'q' -> KeyEvent.VK_Q;
            case 'r' -> KeyEvent.VK_R;
            case 's' -> KeyEvent.VK_S;
            case 't' -> KeyEvent.VK_T;
            case 'u' -> KeyEvent.VK_U;
            case 'v' -> KeyEvent.VK_V;
            case 'w' -> KeyEvent.VK_W;
            case 'x' -> KeyEvent.VK_X;
            case 'y' -> KeyEvent.VK_Y;
            case 'z' -> KeyEvent.VK_Z;
            case '0' -> KeyEvent.VK_0;
            case '1' -> KeyEvent.VK_1;
            case '2' -> KeyEvent.VK_2;
            case '3' -> KeyEvent.VK_3;
            case '4' -> KeyEvent.VK_4;
            case '5' -> KeyEvent.VK_5;
            case '6' -> KeyEvent.VK_6;
            case '7' -> KeyEvent.VK_7;
            case '8' -> KeyEvent.VK_8;
            case '9' -> KeyEvent.VK_9;
            default -> -1;
        };

    }
// 调用：typeText(robot, "TX123456");


    /**
     * 剪贴板粘贴（支持中文！推荐）
     */
    public static void pasteText(String text) {
        StringSelection selection = new StringSelection(text);
        Clipboard clipboard = Toolkit.getDefaultToolkit().getSystemClipboard();
        clipboard.setContents(selection, null);
        // Ctrl+V
        robot.keyPress(KeyEvent.VK_CONTROL);
        robot.keyPress(KeyEvent.VK_V);
        robot.keyRelease(KeyEvent.VK_V);
        robot.keyRelease(KeyEvent.VK_CONTROL);
    }

    // 字符转keyCode简易映射
    private static int getKeyCode(char c) {
        if (c >= 'a' && c <= 'z') return KeyEvent.VK_A + (c - 'a');
        if (c >= 'A' && c <= 'Z') return KeyEvent.VK_A + (c - 'A');
        if (c >= '0' && c <= '9') return KeyEvent.VK_0 + (c - '0');
        return switch (c) {
            case ' ' -> KeyEvent.VK_SPACE;
            case '.' -> KeyEvent.VK_PERIOD;
            case '-' -> KeyEvent.VK_MINUS;
            default -> -1;
        };
    }

    /**
     * Ctrl + Y 恢复
     */
    public static void ctrlY() {
        robot.keyPress(KeyEvent.VK_CONTROL);
        robot.keyPress(KeyEvent.VK_Y);
        robot.keyRelease(KeyEvent.VK_Y);
        robot.keyRelease(KeyEvent.VK_CONTROL);
        robot.delay(50);
    }

    /**
     * 回车 Enter
     */
    public static void enter() {
        robot.keyPress(KeyEvent.VK_ENTER);
        robot.keyRelease(KeyEvent.VK_ENTER);
        robot.delay(50);
    }
    /**
     * F8按键
     */
    public static void f8() {
        robot.keyPress(KeyEvent.VK_F8);
        robot.keyRelease(KeyEvent.VK_F8);
        robot.delay(50);
    }
    public static void f5() {
        robot.keyPress(KeyEvent.VK_F5);
        robot.keyRelease(KeyEvent.VK_F5);
        robot.delay(50);
    }

    public static void ctrlV() {
        robot.keyPress(KeyEvent.VK_CONTROL);
        robot.keyPress(KeyEvent.VK_V);
        robot.keyRelease(KeyEvent.VK_V);
        robot.keyRelease(KeyEvent.VK_CONTROL);
        robot.delay(50);

    }
    public static void ctrlA() {
        robot.keyPress(KeyEvent.VK_CONTROL);
        robot.keyPress(KeyEvent.VK_A);
        robot.keyRelease(KeyEvent.VK_A);
        robot.keyRelease(KeyEvent.VK_CONTROL);
        robot.delay(50);

    }
    public static void winD() throws AWTException {
        Robot robot = new Robot();
        robot.keyPress(KeyEvent.VK_WINDOWS);
        robot.keyPress(KeyEvent.VK_D);
        robot.keyRelease(KeyEvent.VK_D);
        robot.keyRelease(KeyEvent.VK_WINDOWS);
    }

    public  static void altC() {
        robot.keyPress(KeyEvent.VK_ALT);
        robot.keyPress(KeyEvent.VK_C);
        robot.keyRelease(KeyEvent.VK_C);
        robot.keyRelease(KeyEvent.VK_ALT);
        robot.delay(50);

    }

    public static void esc() {
        robot.keyPress(KeyEvent.VK_ESCAPE);
        robot.keyRelease(KeyEvent.VK_ESCAPE);
        robot.delay(50);
    }


    public static void Wshibie(int x1, int y1, int x2, int y2, String PATH) throws AWTException, InterruptedException {
        while (true) {
            double sS=shibie(x1,y1,x2,y2,PATH);
            if (sS>0.8){
                break;
            }
            else {
                sleep(2000);
            }
        }
    }
    public static void Nshibie(int x1, int y1, int x2, int y2, String PATH) throws AWTException, InterruptedException {
        while (true) {
            double sS=shibie(x1,y1,x2,y2,PATH);
            System.out.println(sS);
            if (sS<0.8){
                break;
            }
            else {
                sleep(2000);
            }
        }
    }


}

