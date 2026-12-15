package dev.heart.p11desktopcrop;
public class PolicyTest {
    static int passed;
    static boolean check(int[] a) {
        return CropPolicy.eligible(a[0],a[1],a[2],a[3],a[4],a[5]!=0,a[6]!=0,a[7],a[8],a[9],a[10],a[11],a[12],a[13]!=0,a[14],a[15]);
    }
    public static void main(String[] args) {
        int[] baseline={1,0,1,1,1,1,1,1,0,0,0,1,1,1,1440,864};
        if (!check(baseline)) throw new AssertionError("recorded open");
        passed++;
        int[] reject={2,64,2,0,2,0,0,2,10,1,1,0,0,0,0,0};
        for (int i=0;i<baseline.length;i++) {
            int[] copy=baseline.clone(); copy[i]=reject[i];
            if (check(copy)) throw new AssertionError("reject field "+i);
            passed++;
        }
        int[] mixed=baseline.clone(); mixed[3]=2; if(!check(mixed)) throw new AssertionError("mixed OPEN + CHANGE"); passed++;
        System.out.println("PASS "+passed+" policy cases");
    }
}
