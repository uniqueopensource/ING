import java.awt.Rectangle;
import java.awt.Robot;
import java.awt.Toolkit;
import java.awt.event.KeyEvent;
import java.nio.file.Path;
import javax.imageio.ImageIO;

/** Fixed keystrokes and screenshots of a disposable Xvfb display; no remote API. */
public final class ScreenProbe {
    public static void main(String[] args) throws Exception {
        if (args.length != 2) throw new IllegalArgumentException("mode and PNG output required");
        Robot robot = new Robot();
        robot.setAutoDelay(80);
        switch (args[0]) {
            case "capture" -> { }
            case "completion" -> chord(robot, KeyEvent.VK_CONTROL, KeyEvent.VK_SPACE);
            case "error" -> {
                robot.keyPress(KeyEvent.VK_F2);
                robot.keyRelease(KeyEvent.VK_F2);
                robot.delay(600);
                chord(robot, KeyEvent.VK_CONTROL, KeyEvent.VK_F1);
            }
            default -> throw new IllegalArgumentException("unknown mode");
        }
        robot.delay(1500);
        Rectangle bounds = new Rectangle(Toolkit.getDefaultToolkit().getScreenSize());
        if (!ImageIO.write(robot.createScreenCapture(bounds), "png", Path.of(args[1]).toFile()))
            throw new IllegalStateException("PNG encoding unavailable");
    }
    private static void chord(Robot robot, int modifier, int key) {
        robot.keyPress(modifier);
        robot.keyPress(key);
        robot.keyRelease(key);
        robot.keyRelease(modifier);
    }
}
