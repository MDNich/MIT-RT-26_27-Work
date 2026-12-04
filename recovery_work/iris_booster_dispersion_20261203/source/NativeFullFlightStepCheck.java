import info.openrocket.core.simulation.listeners.MidControlStepLauncher;
import java.util.Arrays;

/** Numerical check of the MIT engine's non-FC RK4 step, not an ensemble override. */
public class NativeFullFlightStepCheck {
    public static void main(String[] args) throws Exception {
        double step = Double.parseDouble(args[0]);
        if (!(step > 0)) throw new IllegalArgumentException("Positive step required");
        MidControlStepLauncher.theTimeStep = step;
        MidControlStepLauncher.wantedTimeStep = step;
        NativeFullFlight.main(Arrays.copyOfRange(args, 1, args.length));
    }
}
