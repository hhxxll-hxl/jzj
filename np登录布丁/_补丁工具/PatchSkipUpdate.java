import org.objectweb.asm.*;
import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.zip.*;

/**
 * 关闭自动更新校验。
 *
 * 原逻辑（LauncherManager.loadLuncherjars）：
 *     if (curMd5.equals(serverMd5)) 跳过下载;  else 下载覆盖;
 *
 * 改法：把 "String.equals(...)" 调用替换成 "pop; pop; iconst_1"，
 * 也就是让这次比较恒为 true。
 *
 * 为什么这样做：
 *   - 栈效果完全一致（弹出 2 个 String，压入 1 个 int）
 *   - 指令长度完全一致（invokevirtual 是 3 字节，pop/pop/iconst_1 也是 3 字节）
 *   - 控制流、跳转偏移、StackMapTable 全部不变，JVM 校验不会报 VerifyError
 *
 * 早先的版本把 ifne 直接改成 goto，虽然跳转目标相同，但 ifne 会弹出栈顶的 int
 * 而 goto 不弹，导致跳转时栈状态和帧记录不一致，抛
 *   VerifyError: Inconsistent stackmap frames at branch target
 * 登录流程因此被打断。现在改用恒真比较，只影响判断结果，不改栈结构。
 */
public class PatchSkipUpdate {

    static String targetMethod = "loadLuncherjars";
    static int count = 0;

    public static void main(String[] args) throws Exception {
        if (args.length < 2) {
            System.out.println("用法: java PatchSkipUpdate <jar路径> <类内部名> [方法名]");
            return;
        }
        Path jarPath = Paths.get(args[0]);
        String targetEntry = args[1] + ".class";
        if (args.length >= 3) targetMethod = args[2];

        Map<String, byte[]> entries = new LinkedHashMap<String, byte[]>();
        List<String> order = new ArrayList<String>();
        byte[] manifest = null;
        boolean hit = false;

        ZipInputStream zin = new ZipInputStream(new FileInputStream(jarPath.toFile()));
        try {
            ZipEntry e;
            while ((e = zin.getNextEntry()) != null) {
                ByteArrayOutputStream bos = new ByteArrayOutputStream();
                byte[] buf = new byte[8192];
                int n;
                while ((n = zin.read(buf)) > 0) bos.write(buf, 0, n);
                byte[] data = bos.toByteArray();
                if (e.getName().equalsIgnoreCase("META-INF/MANIFEST.MF")) {
                    manifest = data;
                } else if (e.getName().equals(targetEntry)) {
                    data = transform(data);
                    hit = true;
                }
                entries.put(e.getName(), data);
                order.add(e.getName());
            }
        } finally {
            zin.close();
        }

        if (!hit) {
            System.out.println("[失败] jar 中未找到 " + targetEntry + "（客户端版本可能已变化，需要重新分析）");
            System.exit(1);
        }
        System.out.println("改写比较次数: " + count);
        if (count == 0) {
            System.out.println("  该 jar 已是跳过更新的状态，无需改动");
            return;
        }

        Path tmp = Paths.get(jarPath.toString() + ".new");
        ZipOutputStream zout = new ZipOutputStream(new FileOutputStream(tmp.toFile()));
        try {
            if (manifest != null) {
                zout.putNextEntry(new ZipEntry("META-INF/MANIFEST.MF"));
                zout.write(manifest);
                zout.closeEntry();
            }
            for (String name : order) {
                if (name.equalsIgnoreCase("META-INF/MANIFEST.MF")) continue;
                zout.putNextEntry(new ZipEntry(name));
                zout.write(entries.get(name));
                zout.closeEntry();
            }
        } finally {
            zout.close();
        }
        Files.move(tmp, jarPath, StandardCopyOption.REPLACE_EXISTING);
        System.out.println("写回完成: " + jarPath);
    }

    static byte[] transform(byte[] b) {
        ClassReader cr = new ClassReader(b);
        ClassWriter cw = new ClassWriter(cr, ClassWriter.COMPUTE_MAXS);
        ClassVisitor cv = new ClassVisitor(Opcodes.ASM9, cw) {
            @Override
            public MethodVisitor visitMethod(int access, final String name, String desc,
                                             String sig, String[] ex) {
                MethodVisitor mv = super.visitMethod(access, name, desc, sig, ex);
                if (!targetMethod.equals(name)) return mv;
                return new MethodVisitor(Opcodes.ASM9, mv) {
                    @Override
                    public void visitMethodInsn(int opcode, String owner, String n,
                                                String d, boolean itf) {
                        if ("java/lang/String".equals(owner)
                                && "equals".equals(n)
                                && "(Ljava/lang/Object;)Z".equals(d)) {
                            System.out.println("  " + name + ": String.equals -> 恒为真（不改栈结构）");
                            count++;
                            // 原栈: [String, String]  ->  弹出两个，压入 1
                            super.visitInsn(Opcodes.POP);
                            super.visitInsn(Opcodes.POP);
                            super.visitInsn(Opcodes.ICONST_1);
                            return;
                        }
                        super.visitMethodInsn(opcode, owner, n, d, itf);
                    }
                };
            }
        };
        cr.accept(cv, 0);
        return cw.toByteArray();
    }
}
