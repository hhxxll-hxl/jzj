package cn.jzj;
import static me.s.s.*;
import me.s.s;
import me.s.Date;
import java.awt.*;
import java.io.IOException;
import java.util.HashMap;
import java.util.Map;

class Jzj{

    public void bc(String name) throws InterruptedException, AWTException {
        sleep(1000);
        clickRight(287,278);
        sleep(1500);
        click(359,403);
        sleep(1500);
        s.Wshibie(1128,718,1165,742,"C:\\Users\\huang\\Desktop\\config\\res\\bc.png");
        sleep(1000);
        pasteText(name);
        sleep(1000);
        click(1144,730);
        sleep(2500);
        click(907,565);
    }
    public void dl10071() throws AWTException, InterruptedException {
      s.ctrlY();
      s.sleep(1000);
      s.typeText("10071");
      s.sleep(1000);
      s.Wshibie(790,342,895,374,"C:\\Users\\huang\\Desktop\\config\\res\\10071.png");
      s.enter();
      s.sleep(1000);
    }
    public void dl10021() throws AWTException, InterruptedException {
      s.ctrlY();
      s.sleep(1000);
      s.typeText("10021");
      s.sleep(1000);
      s.Wshibie(790,342,895,374,"C:\\Users\\huang\\Desktop\\config\\res\\dl10021.png");
      s.enter();
      s.sleep(1000);
    }
    public void dl10074() throws AWTException, InterruptedException {
        s.ctrlY();
        s.sleep(1000);
        s.typeText("10074");
        s.sleep(1000);
        s.Wshibie(790,342,895,374,"C:\\Users\\huang\\Desktop\\config\\res\\dl10074.png");
        s.enter();
        s.sleep(1000);
    }
    public void dl81035() throws AWTException, InterruptedException {
        s.ctrlY();
        s.sleep(1000);
        s.typeText("81035");
        s.sleep(1000);
        s.Wshibie(790,342,895,374,"C:\\Users\\huang\\Desktop\\config\\res\\dl81035.png");
        s.enter();
        s.sleep(1000);
    }
    public void cx10071(int date1,int date2,String type) throws AWTException, InterruptedException, IOException {
        //变量
        String sj1="";
        String sj2="";
        if (date2==0){
            sj1=Date.timeAdd("day",-1*date1-6);
            sj2=Date.timeAdd("day",-1*date1);
        } else if (date2==1) {
            Map<String,String> config=map("./config.txt");
            sj1="2026"+config.get("月")+"01";
            sj2=Date.timeAdd("day",-1*date1);
        }
        else if (date2==2) {
            Map<String,String> config=map("./config.txt");
            int y=Integer.parseInt(config.get("月"))-1;
            sj1="2026"+y+"01";
            sj2="2026"+y+Date.timeAdd("day",-1*date1).substring(Date.timeAdd("day",-1*date1).length()-2);
        }
        else {
            sj2=Date.timeAdd("day",-1*date1);
            sj1=Date.timeAdd("day",-1*date1);
        }
        //逻辑实现
        s.sleep(1000);
        s.Wshibie(11,70,55,94,"C:\\Users\\huang\\Desktop\\config\\res\\10071查询.png");
        s.sleep(2000);
        s.click(32,90);
        s.sleep(1000);
        s.Wshibie(639,119,795,141,"C:\\Users\\huang\\Desktop\\config\\res\\10071查询条件.png");
        s.sleep(2000);
        s.altC();
        s.sleep(1000);
        s.doubleClickLeft(971,205);
        s.sleep(1000);
        s.ctrlA();
        s.sleep(1000);
        //输入时间1
        s.typeText(sj1);
        s.sleep(1000);
        s.doubleClickLeft(1157,199);
        s.sleep(1000);
        s.ctrlA();
        s.sleep(1000);
        //输出时间2
        s.typeText(sj2);
        s.sleep(1000);
        s.click(642,381);
        s.sleep(1000);
        s.click(916,382);
        s.sleep(1000);
        s.pasteText(type);
        s.sleep(1000);
        s.enter();
        s.sleep(1000);
    }

    public void cx10074(int date1) throws AWTException, InterruptedException {
        //变量
        String sj1=Date.timeAdd("day",-1*date1-6);
        String sj2=Date.timeAdd("day",-1*date1);
        //逻辑实现
        s.sleep(1000);
        s.Wshibie(11,70,55,94,"C:\\Users\\huang\\Desktop\\config\\res\\10074查询.png");
        s.sleep(2000);
        s.click(32,90);
        s.sleep(1000);
        s.shibie(639,361,793,382,"C:\\Users\\huang\\Desktop\\config\\res\\10074查询条件.png");
        s.sleep(2000);
        s.altC();
        s.sleep(1000);
        s.doubleClickLeft(968,444);
        s.sleep(1000);
        s.ctrlA();
        s.sleep(1000);
        //输入时间1
        s.typeText(sj1);
        s.sleep(1000);
        s.doubleClickLeft(1136,440);
        s.sleep(1000);
        s.ctrlA();
        s.sleep(1000);
        //输出时间2
        s.typeText(sj2);
        s.sleep(1000);
        s.enter();
        s.sleep(1000);
    }
    public void cx10074(int date1,int date2) throws AWTException, InterruptedException, IOException {
        //变量
        String sj1="";
        String sj2="";
        if (date2==0){
            sj1=Date.timeAdd("day",-1*date1-6);
            sj2=Date.timeAdd("day",-1*date1);
        } else if (date2==1) {
            Map<String,String> config=map("./config.txt");
            sj1="2026"+config.get("月")+"01";
            sj2=Date.timeAdd("day",-1*date1);
        }
        else if (date2==2) {
            Map<String,String> config=map("./config.txt");
            int y=Integer.parseInt(config.get("月"))-1;
            sj1="2026"+y+"01";
            sj2="2026"+y+Date.timeAdd("day",-1*date1).substring(Date.timeAdd("day",-1*date1).length()-2);
        }
        else {
            sj2=Date.timeAdd("day",-1*date1);
            sj1=Date.timeAdd("day",-1*date1);
        }
        //逻辑实现
        s.sleep(1000);
        s.Wshibie(11,70,55,94,"C:\\Users\\huang\\Desktop\\config\\res\\10074查询.png");
        s.sleep(2000);
        s.click(32,90);
        s.sleep(1000);
        s.shibie(639,361,793,382,"C:\\Users\\huang\\Desktop\\config\\res\\10074查询条件.png");
        s.sleep(2000);
        s.altC();
        s.sleep(1000);
        s.doubleClickLeft(968,444);
        s.sleep(1000);
        s.ctrlA();
        s.sleep(1000);
        //输入时间1
        s.typeText(sj1);
        s.sleep(1000);
        s.doubleClickLeft(1136,440);
        s.sleep(1000);
        s.ctrlA();
        s.sleep(1000);
        //输出时间2
        s.typeText(sj2);
        s.sleep(1000);
        s.enter();
        s.sleep(1000);
    }
    public void cx81035(int date1,int date2) throws AWTException, InterruptedException, IOException {
        //变量
        String sj1="";
        String sj2="";
        if (date2==0){
             sj1=Date.timeAdd("day",-1*date1-6);
             sj2=Date.timeAdd("day",-1*date1);
        } else if (date2==1) {
            Map<String,String> config=map("./config.txt");
             sj1="2026"+config.get("月")+"01";
            sj2=Date.timeAdd("day",-1*date1);
        }
        else if (date2==2) {
            Map<String,String> config=map("./config.txt");
            int y=Integer.parseInt(config.get("月"))-1;
            sj1="2026"+y+"01";
            sj2="2026"+y+Date.timeAdd("day",-1*date1).substring(Date.timeAdd("day",-1*date1).length()-2);
        }
        else {
            sj1=Date.timeAdd("day",-1*date1);
            sj2=Date.timeAdd("day",-1*date1);
        }
        //逻辑实现
        s.sleep(1000);
        s.shibie(65,75,98,96,"C:\\Users\\huang\\Desktop\\config\\res\\cx81035.png");
        s.sleep(2000);
        s.click(83,81);
        s.sleep(1000);
        s.shibie(642,339,793,361,"C:\\Users\\huang\\Desktop\\config\\res\\81035查询条件.png");
        s.sleep(2000);
        s.altC();
        s.sleep(1000);
        s.doubleClickLeft(968,638);
        s.sleep(1000);
        s.ctrlA();
        s.sleep(1000);
        //输入时间1
        s.typeText(sj1);
        s.sleep(1000);
        s.doubleClickLeft(1151,641);
        s.sleep(1000);
        s.ctrlA();
        s.sleep(1000);
        //输出时间2
        s.typeText(sj2);
        s.sleep(1000);
        s.enter();
        s.sleep(1000);
    }
    public void cx10021(int date1,int date2) throws AWTException, InterruptedException, IOException {
        //变量
        String sj1="";
        String sj2="";
        if (date2==0){
             sj1=Date.timeAdd("day",-1*date1-6);
             sj2=Date.timeAdd("day",-1*date1);
        } else if (date2==1) {
            Map<String,String> config=map("./config.txt");
             sj1="2026"+config.get("月")+"01";
            sj2=Date.timeAdd("day",-1*date1);
        }
        else if (date2==2) {
            Map<String,String> config=map("./config.txt");
            int y=Integer.parseInt(config.get("月"))-1;
            sj1="2026"+y+"01";
            sj2="2026"+y+Date.timeAdd("day",-1*date1).substring(Date.timeAdd("day",-1*date1).length()-2);
        }
        else  {
            sj1=Date.timeAdd("day",-1*date1);
            sj2=Date.timeAdd("day",-1*date1);
        }
        //逻辑实现
        s.sleep(1000);
        s.Wshibie(115,75,146,96,"C:\\Users\\huang\\Desktop\\config\\res\\cx10021.png");
        s.sleep(2000);
        s.click(134,83);
        s.sleep(1000);
        s.Wshibie(639,121,797,142,"C:\\Users\\huang\\Desktop\\config\\res\\10021查询条件.png");
        s.sleep(2000);
        s.altC();
        s.sleep(1000);
        s.doubleClickLeft(964,566);
        s.sleep(1000);
        s.ctrlA();
        s.sleep(1000);
        //输入时间1
        s.typeText(sj1);
        s.sleep(1000);
        s.doubleClickLeft(1127,565);
        s.sleep(1000);
        s.ctrlA();
        s.sleep(1000);
        //输出时间2
        s.typeText(sj2);
        s.sleep(1000);
        s.enter();
        s.sleep(1000);
    }
}




class Tool{
    public static void main(String[] args) throws IOException, InterruptedException, AWTException {
        Jzj jzj = new Jzj();
        Map<String,String> config = s.map("./config.txt");
        String sj=config.get("日");
        int shijian=Integer.parseInt(sj);
        String gh=config.get("工号");
        String mm=config.get("密码");
        s.jzjDL(gh,mm);
        //10074
        jzj.dl10074();
        jzj.cx10074(shijian);
        jzj.bc("营业1");
        jzj.cx10074(shijian+7);
        jzj.bc("营业2");
        jzj.cx10074(shijian,1);
        jzj.bc("营业3");
        jzj.cx10074(shijian,2);
        jzj.bc("营业4");
        jzj.cx10074(shijian+2,3);
        jzj.bc("营业5");
        //81035
        jzj.dl81035();
        jzj.cx81035(shijian,0);
        jzj.bc("奖金1");
        jzj.cx81035(shijian+7,0);
        jzj.bc("奖金2");
        jzj.cx81035(shijian,1);
        jzj.bc("奖金3");
        jzj.cx81035(shijian,2);
        jzj.bc("奖金4");
        //10071
        jzj.dl10071();
        jzj.cx10071(shijian,0,config.get("主推1"));
        jzj.bc("主推1");
        jzj.cx10071(shijian+7,0,config.get("主推1"));
        jzj.bc("主推2");
        jzj.cx10071(shijian,1,config.get("主推1"));
        jzj.bc("主推3");
        jzj.cx10071(shijian,2,config.get("主推1"));
        jzj.bc("主推4");
        jzj.dl10021();
        jzj.cx10021(shijian,0);
        jzj.bc("会员1");
    }
}