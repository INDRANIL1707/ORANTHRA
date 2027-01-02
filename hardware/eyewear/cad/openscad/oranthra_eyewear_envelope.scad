// ORANTHRA iWare parametric eyewear envelope — concept only.
// No optical prescription, fit claim, FEA or production drawing.
include <parameters.generated.scad>;
$fn=32;
front_x=lens_spacing/2;

module lens_frame(x) {
  translate([x,0,0]) rotate([90,0,0]) difference() {
    scale([lens_width/2,lens_height/2,1]) cylinder(h=3,r=1,center=true);
    scale([(lens_width-2*rim_thickness)/2,(lens_height-2*rim_thickness)/2,1]) cylinder(h=4,r=1,center=true);
  }
}
module lens_substrate(x) {
  color([0.32,0.72,0.86,0.22]) translate([x,-1,0]) rotate([90,0,0])
    scale([carrier_width/2,carrier_height/2,1]) cylinder(h=carrier_thickness,r=1,center=true);
}
module bridge() {
  hull() {
    translate([0,0,1.5]) cube([bridge_width,3,2.4],center=true);
    translate([0,-1,-bridge_height/2]) cube([bridge_width*.7,2.4,2],center=true);
  }
}
module nose_support(s) {
  translate([s*bridge_width*.4,2.4,-nose_pad_drop]) hull() {
    translate([s*1.5,0,1.1]) sphere(r=.9);
    translate([s*4,2.2,0]) sphere(r=.9);
  }
  translate([s*(bridge_width*.4+4),4.4,-nose_pad_drop]) scale([1.2,.72,.42]) sphere(r=2.7);
}
module hinge(x) {
  translate([x,-2,0]) {
    for(z=[-2.3,0,2.3]) translate([0,0,z]) cylinder(h=1.8,r=hinge_radius,center=true);
    cylinder(h=8,r=hinge_pin_radius,center=true);
  }
  translate([x,-4.3,-3.2]) cylinder(h=1.4,r=hinge_radius*1.15,center=true);
  translate([x,-4.3,3.2]) cylinder(h=1.4,r=hinge_radius*1.15,center=true);
  translate([x,-4.7,0]) hull() {
    translate([0,0,-4]) scale([1.1,1,.8]) sphere(r=2.2);
    translate([0,-1.2,4]) scale([1.1,1,.8]) sphere(r=2.2);
  }
}
module temple(length,bay) {
  translate([0,-6,-1]) difference() {
    hull() {
      sphere(r=temple_width/2.2);
      translate([0,-length*.72,0]) scale([1,.85,.85]) sphere(r=temple_width/2);
      translate([0,-length,-1.2]) scale([.72,.7,.72]) sphere(r=temple_width/2);
    }
    translate([0,-length*.45,0]) cube([temple_width-2*temple_wall,bay,temple_height-2*temple_wall],center=true);
  }
}
module cameras() {
  for(x=[-front_x-12,front_x+12]) translate([x,-4,lens_height*.36]) rotate([90,0,0]) {
    cylinder(h=2.5,r=outward_camera_diameter/2+.9,center=true);
    translate([0,0,-1.4]) cylinder(h=.8,r=outward_camera_diameter/2,center=true);
  }
  for(x=[-front_x,front_x]) translate([x,4,-lens_height*.28]) rotate([90,0,0])
    cylinder(h=2.5,r=inward_camera_diameter/2+.8,center=true);
}
module optical_pod() {
  px=front_x+5.5; py=-4; pz=lens_height*.37;
  translate([px,py,pz]) hull() {
    translate([-optical_pod_width/2+2,0,0]) scale([1,.7,.86]) sphere(r=optical_pod_height/2);
    translate([optical_pod_width/2-2,-1,0]) scale([1,.7,.86]) sphere(r=optical_pod_height/2);
  }
  translate([px+optical_pod_width/2-.8,py-1.2,pz]) rotate([0,90,0]) cylinder(h=optical_pod_depth*.55,r=relay_diameter/2,center=true);
}
module coupler_datum_marker() {
  color([.2,.78,.88,.25]) translate([front_x+coupler_marker_offset_x,-2.8,coupler_marker_offset_z])
    cube([coupler_marker_width,.18,coupler_marker_height],center=true);
}
module front_assembly() {
  color([.1,.12,.14]) {
    lens_frame(-front_x); lens_frame(front_x); bridge();
    for(x=[-hinge_span/2+5,hinge_span/2-5]) hinge(x);
  }
  lens_substrate(-front_x); lens_substrate(front_x);
  cameras(); nose_support(-1); nose_support(1); optical_pod(); coupler_datum_marker();
  color([.025,.03,.035]) for(x=[-50,-42,42,50])
    translate([x,-3.7,-lens_height*.42]) rotate([90,0,0]) cylinder(h=.65,r=microphone_diameter/2,center=true);
  translate([hinge_span/2-5,-8,0]) sphere(r=status_window_diameter/2);
}
module temples() {
  for(x=[-hinge_span/2+5,hinge_span/2-5]) translate([x,-2.5,0]) rotate([0,0,x<0?-3:3]) temple(temple_length,x<0?left_temple_bay_length:right_temple_bay_length);
  for(x=[-hinge_span/2+5,hinge_span/2-5]) {
    translate([x,-6-temple_length*.32,-1]) color([.18,.42,.65,.85]) cube([temple_width*.62,min(38,pcb_length),2],center=true);
    translate([x,-6-temple_length*.54,-2]) color([.35,.55,.32,.8]) cube([temple_width*.55,min(42,battery_length),battery_height],center=true);
    translate([x,-temple_length*.28,-1]) color([.23,.27,.31]) cube([temple_width*.78,touch_surface_length,.65],center=true);
  }
}
front_assembly();
temples();