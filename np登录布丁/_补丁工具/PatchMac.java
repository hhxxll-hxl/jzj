import org.objectweb.asm.*;
import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.zip.*;

/**
 * 把 jar 里指定类的 getMacaddress() / getMacaddress0() 方法体，
 * 替换成"返回一个固定 MAC 的字符串数组"。
 */
public class PatchMac {

    static final String[] TARGETS = {"getMacaddress", "getMacaddress0"};
    static String MAC = "04-D9-C8-C3-A0-3C";

    public static void main(String[] args) throws Exception {
        if (args.length < 2) {
            System.out.println("用法: java PatchMac <jar路径> <类内部名> [MAC]");
            return;
        }
        Path jarPath = Paths.get(args[0]);
        String targetEntry = args[1] + ".class";
        if (args.length >= 3) MAC = args[2];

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
                    System.out.println("已改造: " + targetEntry + " -> " + data.length + " 字节");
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
        ClassWriter cw = new ClassWriter(ClassWriter.COMPUTE_MAXS);
        ClassVisitor cv = new ClassVisitor(Opcodes.ASM9, cw) {
            @Override
            public MethodVisitor visitMethod(int access, String name, String desc,
                                             String sig, String[] ex) {
                final MethodVisitor delegate = super.visitMethod(access, name, desc, sig, ex);
                boolean target = false;
                for (String t : TARGETS) {
                    if (t.equals(name) && "()[Ljava/lang/String;".equals(desc)) {
                        target = true;
                        break;
                    }
                }
                if (!target) return delegate;
                // 丢弃原方法体，换成 return new String[]{MAC};
                return new MethodVisitor(Opcodes.ASM9) {
                    @Override
                    public void visitEnd() {
                        delegate.visitCode();
                        delegate.visitInsn(Opcodes.ICONST_1);
                        delegate.visitTypeInsn(Opcodes.ANEWARRAY, "java/lang/String");
                        delegate.visitInsn(Opcodes.DUP);
                        delegate.visitInsn(Opcodes.ICONST_0);
                        delegate.visitLdcInsn(MAC);
                        delegate.visitInsn(Opcodes.AASTORE);
                        delegate.visitInsn(Opcodes.ARETURN);
                        delegate.visitMaxs(0, 0);
                        delegate.visitEnd();
                    }
                };
            }
        };
        cr.accept(cv, 0);
        return cw.toByteArray();
    }
}
