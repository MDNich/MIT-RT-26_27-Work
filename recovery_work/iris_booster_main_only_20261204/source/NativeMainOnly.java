import com.google.inject.*;
import com.google.inject.util.Modules;
import jakarta.json.Json;
import info.openrocket.core.database.motor.*;
import info.openrocket.core.file.*;
import info.openrocket.core.file.motor.RASPMotorLoader;
import info.openrocket.core.masscalc.MassCalculator;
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

/** Fresh native launch-to-ground checks of main-only recovery at apogee. */
public class NativeMainOnly {
    static class WindAndBooster extends AbstractSimulationListener {
        final double speed, from, gain, turn;
        WindAndBooster(double s, double f, double g, double t) {speed=s;from=f;gain=g;turn=t;}
        Coordinate wind(double h) {
            double f=Math.max(0,Math.min(1,(h-10)/(16000*.3048-10)));
            double v=speed*(1+(gain-1)*f), a=from+turn*f;
            return new Coordinate(v*Math.sin(a),v*Math.cos(a),0);
        }
        @Override public Coordinate preWindModel(SimulationStatus s) {return wind(s.getRocketPosition().z);}
        @Override public boolean preStep(SimulationStatus s) throws info.openrocket.core.simulation.exception.SimulationException {
            if(!s.getConfiguration().isStageActive(1)) {
                s.getEventQueue().clear();
                s.addEvent(new FlightEvent(FlightEvent.Type.SIMULATION_END,s.getSimulationTime()));
                return false;
            }
            return true;
        }
        @Override public boolean isSystemListener() {return true;}
    }
    static double at(FlightDataBranch b, FlightDataType type, double time) {
        var times=b.get(TYPE_TIME); var values=b.get(type);
        for(int i=0;i<times.size();i++) if(times.get(i)>=time) {
            if(i==0 || times.get(i)==time)return values.get(i);
            double f=(time-times.get(i-1))/(times.get(i)-times.get(i-1));
            return values.get(i-1)+f*(values.get(i)-values.get(i-1));
        }
        return values.get(values.size()-1);
    }
    public static void main(String[] args) throws Exception {
        Locale.setDefault(Locale.US);
        Path root=Path.of(args[0]),cases=Path.of(args[1]),output=Path.of(args[2]);
        System.setOut(new PrintStream(OutputStream.nullOutputStream()));
        double expectedMass;
        try(var reader=Json.createReader(Files.newBufferedReader(root.resolve("results/config.json")))) {
            expectedMass=reader.readObject().getJsonNumber("mass_kg").doubleValue();
        }
        System.setProperty("openrocket.bypass.presets","true");
        System.setProperty("openrocket.bypass.motors","true");
        var db=new ThrustCurveMotorSetDatabase();var gui=new GuiModule();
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
        try(var out=new PrintWriter(Files.newBufferedWriter(output))) {
            for(int index=1;index<lines.size();index++) {
                String[] c=lines.get(index).split(",");
                var loader=new GeneralRocketLoader(root.resolve("inputs/Iris-iteration5.ork").toFile());
                var doc=loader.load();var sim=doc.getSimulation(1);var cfg=sim.getActiveConfiguration();
                var digests=new HashSet<String>();
                for(var m:cfg.getActiveMotors())digests.add(m.getMotor().getDigest());
                if(!digests.equals(Set.of("066822f32352a554bc272a1a2ff5dc0e","86c6facdbe79d4108b94d1620fd3ea9c")))throw new IllegalStateException("Motor mismatch");
                if(!sim.getSimulationExtensions().isEmpty())throw new IllegalStateException("Unexpected extension");
                for(var component:cfg.getRocket()) {
                    if(!(component instanceof Parachute p)||p.getStageNumber()!=1)continue;
                    if(!p.isMassOverridden() || p.getOverrideMass()!=0)throw new IllegalStateException("Recovery mass budget changed");
                    var d=p.getDeploymentConfigurations().getDefault().clone();
                    d.setDeployEvent(DeploymentConfiguration.DeployEvent.NEVER);
                    if(p.getName().equals("Boost Main Parachute")) {
                        p.setDiameter(Double.parseDouble(c[7]));p.setCD(Double.parseDouble(c[8]));
                        p.setLineCount(6);p.setLineLength(3.048);
                        p.setMaterial(Material.newMaterial(Material.Type.SURFACE,"1.1 oz/yd2 ripstop nylon",1.1*.028349523125/.9144/.9144,true));
                        d.setDeployEvent(DeploymentConfiguration.DeployEvent.APOGEE);d.setDeployDelay(0);
                    }
                    p.getDeploymentConfigurations().set(cfg.getFlightConfigurationID(),d);
                }
                var booster=cfg.clone();booster.setOnlyStage(1);booster=booster.clone();
                double mass=MassCalculator.calculateBurnout(booster).getMass();
                if(Math.abs(mass-expectedMass)>1e-8)throw new IllegalStateException("Packed mass changed");
                var opts=sim.getOptions();
                opts.setRandomSeed(12345);opts.setLaunchRodLength(1.0);
                opts.setLaunchLatitude(42.70416776971639);opts.setLaunchLongitude(-77.19029501648315);
                opts.setLaunchAltitude(268.603118896);opts.setISAAtmosphere(true);
                opts.setGeodeticComputation(GeodeticComputationStrategy.FLAT);
                opts.getAverageWindModel().setAverage(0);opts.getAverageWindModel().setStandardDeviation(0);
                opts.setWindModelType(info.openrocket.core.models.wind.WindModelType.AVERAGE);
                var wind=new WindAndBooster(Double.parseDouble(c[3]),Double.parseDouble(c[4]),Double.parseDouble(c[5]),Double.parseDouble(c[6]));
                sim.simulate(wind);
                FlightDataBranch b=null;
                for(var branch:sim.getSimulatedData().getBranches())if(branch.getName().equals("Booster"))b=branch;
                boolean complete=b!=null && b.getLastEvent(FlightEvent.Type.GROUND_HIT)!=null;
                if(complete!=Boolean.parseBoolean(c[9]))throw new IllegalStateException("Unexpected ascent outcome: "+Arrays.toString(c));
                var result=new LinkedHashMap<String,Object>();
                result.put("variant",c[0]);result.put("regime",c[1]);result.put("case_id",c[2]);
                result.put("complete",complete);result.put("diameter_m",Double.parseDouble(c[7]));
                result.put("cd",Double.parseDouble(c[8]));result.put("mass_kg",mass);
                result.put("warnings",sim.getSimulatedData().getWarningSet().toString());
                if(complete) {
                    var deployments=b.getEvents().stream().filter(e->e.getType()==FlightEvent.Type.RECOVERY_DEVICE_DEPLOYMENT).toList();
                    if(deployments.size()!=1 || !deployments.get(0).getSource().getName().equals("Boost Main Parachute"))
                        throw new IllegalStateException("Not a main-only deployment");
                    int apex=0;for(int j=1;j<b.getLength();j++)if(b.get(TYPE_ALTITUDE).get(j)>b.get(TYPE_ALTITUDE).get(apex))apex=j;
                    result.put("apogee_time_s",b.get(TYPE_TIME).get(apex));result.put("apogee_agl_m",b.get(TYPE_ALTITUDE).get(apex));
                    result.put("apogee_east_m",b.get(TYPE_POSITION_X).get(apex));result.put("apogee_north_m",b.get(TYPE_POSITION_Y).get(apex));
                    result.put("apogee_vx_mps",b.get(TYPE_VELOCITY_X).get(apex));result.put("apogee_vy_mps",b.get(TYPE_VELOCITY_Y).get(apex));
                    result.put("landing_time_s",b.getLast(TYPE_TIME));result.put("landing_east_m",b.getLast(TYPE_POSITION_X));
                    result.put("landing_north_m",b.getLast(TYPE_POSITION_Y));result.put("landing_vertical_mps",-b.getLast(TYPE_VELOCITY_Z));
                    double tm=deployments.get(0).getTime();
                    double h=at(b,TYPE_ALTITUDE,tm),vx=at(b,TYPE_VELOCITY_X,tm),vy=at(b,TYPE_VELOCITY_Y,tm),vz=at(b,TYPE_VELOCITY_Z,tm);
                    result.put("main_time_s",tm);result.put("main_height_m",h);result.put("main_vz_mps",vz);
                    result.put("main_airspeed_mps",new Coordinate(vx,vy,vz).add(wind.wind(h)).length());
                    result.put("deployments",1);
                    if(c[1].equals("calm")) {
                        try(var tr=new PrintWriter(Files.newBufferedWriter(root.resolve("results/native/"+c[0]+"_calm.csv")))) {
                            tr.println("time_s,altitude_agl_m,east_m,north_m,vx_mps,vy_mps,vz_mps,mass_kg");
                            for(int j=0;j<b.getLength();j++)tr.printf("%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g%n",b.get(TYPE_TIME).get(j),b.get(TYPE_ALTITUDE).get(j),b.get(TYPE_POSITION_X).get(j),b.get(TYPE_POSITION_Y).get(j),b.get(TYPE_VELOCITY_X).get(j),b.get(TYPE_VELOCITY_Y).get(j),b.get(TYPE_VELOCITY_Z).get(j),b.get(TYPE_MASS).get(j));
                        }
                    }
                }
                out.println(Json.createObjectBuilder(result).build());out.flush();
                System.err.println(index+"/"+(lines.size()-1)+" native checks");
            }
        }
        System.exit(0);
    }
}
