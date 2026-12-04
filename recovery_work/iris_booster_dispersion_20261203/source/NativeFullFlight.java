import com.google.inject.*;
import com.google.inject.util.Modules;
import info.openrocket.core.database.motor.*;
import info.openrocket.core.file.*;
import info.openrocket.core.file.motor.RASPMotorLoader;
import info.openrocket.core.material.Material;
import info.openrocket.core.plugin.PluginModule;
import info.openrocket.core.rocketcomponent.*;
import info.openrocket.core.simulation.*;
import info.openrocket.core.simulation.listeners.AbstractSimulationListener;
import info.openrocket.core.startup.Application;
import info.openrocket.core.util.Coordinate;
import info.openrocket.core.util.GeodeticComputationStrategy;
import info.openrocket.swing.startup.GuiModule;
import java.nio.file.*;
import java.io.*;
import java.util.*;
import static info.openrocket.core.simulation.FlightDataType.*;

/** Complete native booster flights for the exact wind profiles in the recovery study.
 * The detached sustainer branch is stopped after separation; its trajectory cannot
 * affect the booster. Launch, full-stack ascent, separation, booster coast, drogue,
 * main and ground hit are all integrated by the native engine.
 */
public class NativeFullFlight {
    static class WindAndBranch extends AbstractSimulationListener {
        final double speed, from, gain, turn;
        final boolean prune;
        WindAndBranch(double s,double f,double g,double t,boolean p) {speed=s;from=f;gain=g;turn=t;prune=p;}
        @Override public Coordinate preWindModel(SimulationStatus status) {
            double f=Math.max(0,Math.min(1,(status.getRocketPosition().z-10)/(16000*.3048-10)));
            double v=speed*(1+(gain-1)*f), a=from+turn*f;
            // OR adds this meteorological FROM vector to ground velocity.
            return new Coordinate(v*Math.sin(a),v*Math.cos(a),0);
        }
        @Override public boolean preStep(SimulationStatus status) throws info.openrocket.core.simulation.exception.SimulationException {
            if(prune && !status.getConfiguration().isStageActive(1)) {
                status.getEventQueue().clear();
                status.addEvent(new FlightEvent(FlightEvent.Type.SIMULATION_END,status.getSimulationTime()));
                return false;
            }
            return true;
        }
        @Override public boolean isSystemListener() {return true;}
    }
    public static void main(String[] args) throws Exception {
        Locale.setDefault(Locale.US);
        Path root=Path.of(args[0]), cases=Path.of(args[1]), output=Path.of(args[2]);
        boolean prune=args.length<4 || !args[3].equals("unpruned");
        double railLength=args.length<5?1.0:Double.parseDouble(args[4]);
        System.setOut(new PrintStream(OutputStream.nullOutputStream()));
        var db=new ThrustCurveMotorSetDatabase();
        System.setProperty("openrocket.bypass.presets","true");
        System.setProperty("openrocket.bypass.motors","true");
        var gui=new GuiModule();
        Application.setInjector(Guice.createInjector(Modules.override(gui).with(new AbstractModule(){
            protected void configure(){bind(ThrustCurveMotorSetDatabase.class).toInstance(db);bind(MotorDatabase.class).toInstance(db);}
        }),new PluginModule()));
        gui.startLoader();
        for(String name:List.of("booster_17_cdr.eng","sustainer_4_cdr.eng")) {
            try(var f=Files.newInputStream(root.resolve("inputs/"+name))) {
                for(var d:new RASPMotorLoader().load(f,name))db.addMotor(d.build());
            }
        }
        var lines=Files.readAllLines(cases);
        long start=System.nanoTime();
        try(var out=new PrintWriter(Files.newBufferedWriter(output))) {
            out.println("regime,case_id,wind10_mps,wind_from_rad,aloft_gain,turn_rad,apogee_time_s,apogee_agl_m,apogee_east_m,apogee_north_m,apogee_vx_mps,apogee_vy_mps,landing_time_s,landing_east_m,landing_north_m,pad_radius_m,landing_vertical_mps,landing_mass_kg,ground_hit,deployments,booster_warnings,outcome,rail_length_m");
            for(int i=1;i<lines.size();i++) {
                String[] c=lines.get(i).split(",");
                var loader=new GeneralRocketLoader(root.resolve("inputs/Iris-iteration5.ork").toFile());
                var doc=loader.load();var sim=doc.getSimulation(1);var cfg=sim.getActiveConfiguration();
                var digests=new HashSet<String>();
                for(var m:cfg.getActiveMotors())digests.add(m.getMotor().getDigest());
                if(!digests.equals(Set.of("066822f32352a554bc272a1a2ff5dc0e","86c6facdbe79d4108b94d1620fd3ea9c")))throw new IllegalStateException("Motor digests");
                if(!sim.getSimulationExtensions().isEmpty())throw new IllegalStateException("Unexpected extension");
                for(var comp:cfg.getRocket()) {
                    if(!(comp instanceof Parachute p)||p.getStageNumber()!=1)continue;
                    p.getDeploymentConfigurations().set(cfg.getFlightConfigurationID(),p.getDeploymentConfigurations().getDefault().clone());
                    if(p.getName().equals("Boost Main Parachute")) {
                        p.setCD(1.6);p.setLineCount(6);p.setLineLength(3.048);
                        p.setMaterial(Material.newMaterial(Material.Type.SURFACE,"1.1 oz/yd2 ripstop nylon",1.1*.028349523125/(.9144*.9144),true));
                    }
                }
                var opts=sim.getOptions();
                opts.setRandomSeed(12345);
                opts.setLaunchRodLength(railLength);
                opts.setLaunchLatitude(42.70416776971639);opts.setLaunchLongitude(-77.19029501648315);
                opts.setLaunchAltitude(268.603118896);opts.setISAAtmosphere(true);
                opts.setGeodeticComputation(GeodeticComputationStrategy.FLAT);
                opts.getAverageWindModel().setAverage(0);opts.getAverageWindModel().setStandardDeviation(0);
                opts.setWindModelType(info.openrocket.core.models.wind.WindModelType.AVERAGE);
                sim.simulate(new WindAndBranch(Double.parseDouble(c[2]),Double.parseDouble(c[3]),Double.parseDouble(c[4]),Double.parseDouble(c[5]),prune));
                FlightDataBranch b=null;
                for(var branch:sim.getSimulatedData().getBranches())if(branch.getName().equals("Booster"))b=branch;
                boolean boosterBranch=b!=null;
                if(b==null)b=sim.getSimulatedData().getBranch(0);
                boolean ground=b.getLastEvent(FlightEvent.Type.GROUND_HIT)!=null;
                boolean apogee=b.getLastEvent(FlightEvent.Type.APOGEE)!=null;
                long deployments=b.getEvents().stream().filter(e->e.getType()==FlightEvent.Type.RECOVERY_DEVICE_DEPLOYMENT).count();
                int apex=0;for(int j=1;j<b.getLength();j++)if(b.get(TYPE_ALTITUDE).get(j)>b.get(TYPE_ALTITUDE).get(apex))apex=j;
                int last=b.getLength()-1;
                var warnings=new ArrayList<String>();
                for(var e:b.getEvents())if(e.getType()==FlightEvent.Type.SIM_WARN||e.getType()==FlightEvent.Type.TUMBLE||e.getType()==FlightEvent.Type.SIM_ABORT)warnings.add(e.getType()+":"+e.getData());
                String outcome=boosterBranch&&apogee&&ground&&deployments==2?"complete":"aborted_or_incomplete";
                out.printf("%s,%s,%s,%s,%s,%s,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%s,%d,\"%s\",%s,%.6g%n",c[0],c[1],c[2],c[3],c[4],c[5],apogee?b.get(TYPE_TIME).get(apex):Double.NaN,apogee?b.get(TYPE_ALTITUDE).get(apex):Double.NaN,apogee?b.get(TYPE_POSITION_X).get(apex):Double.NaN,apogee?b.get(TYPE_POSITION_Y).get(apex):Double.NaN,apogee?b.get(TYPE_VELOCITY_X).get(apex):Double.NaN,apogee?b.get(TYPE_VELOCITY_Y).get(apex):Double.NaN,ground?b.get(TYPE_TIME).get(last):Double.NaN,ground?b.get(TYPE_POSITION_X).get(last):Double.NaN,ground?b.get(TYPE_POSITION_Y).get(last):Double.NaN,ground?Math.hypot(b.get(TYPE_POSITION_X).get(last),b.get(TYPE_POSITION_Y).get(last)):Double.NaN,ground?-b.get(TYPE_VELOCITY_Z).get(last):Double.NaN,b.get(TYPE_MASS).get(last),ground,deployments,String.join("; ",warnings).replace('"','\''),outcome,railLength);
                out.flush();
                if(i%10==0||i==lines.size()-1)System.err.printf("%d/%d cases in %.1f s%n",i,lines.size()-1,(System.nanoTime()-start)/1e9);
            }
        }
        System.exit(0);
    }
}
