/** The legacy no-FC stepper overrides the requested step with these static values.
 * Change the actual step explicitly for the independent convergence check only.
 */
public class NativeStepConvergence {
    public static void main(String[] args) throws Exception {
        double actualStep = Double.parseDouble(args[3]);
        info.openrocket.core.simulation.listeners.MidControlStepLauncher.theTimeStep = actualStep;
        info.openrocket.core.simulation.listeners.MidControlStepLauncher.wantedTimeStep = actualStep;
        NativeRecovery.main(args);
    }
}
