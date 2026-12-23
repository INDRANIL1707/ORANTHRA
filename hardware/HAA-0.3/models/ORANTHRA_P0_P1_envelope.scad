// ORANTHRA P0/P1 parametric optical/HCI envelope v0.7.0.
// Conceptual envelope only; no anthropometric, optical prescription or DFM lock.
$fn=20;
frame_width=142; front_depth=4.5; lens_height=34; bridge_width=20; bridge_height=8;
lens_span=48; lens_thickness=1.2; temple_length=138; temple_width=7; temple_height=5.5;
hinge_diameter=5.2; hinge_length=8;
module_width=30; module_height=8; module_depth=11; module_x=49; module_y=-42; module_z=-4;
optical_width=13; optical_height=8; optical_depth=8; optical_y=-7;
pupil_radius=8; show_lens=true; show_pupil=true; show_compute=true;
module plate(w,d,t,r=1.5){linear_extrude(height=t) offset(r=r) square([w-2*r,d-2*r]);}
module rim(side){
 translate([side*(bridge_width/2+lens_span/2-1),-front_depth/2,-lens_height/2])
 difference(){
  plate(lens_span+4,front_depth+1,lens_height+1.5,4.5);
  translate([2,0,-.1]) plate(lens_span,front_depth+3,lens_height+1.7,3);
 }
}
module hinge(side){
 translate([side*(frame_width/2-2),-1,0]){
  cylinder(d=hinge_diameter,h=hinge_length,center=true);
  translate([0,0,-hinge_length/2+1]) cylinder(d=hinge_diameter+1.6,h=2);
 }
}
module temple(side){
 translate([side*(frame_width/2-temple_width/2),-temple_length,-temple_height/2])
 rotate([0,0,side*2]) cube([temple_width,temple_length,temple_height]);
}
module compute_module(side){
 translate([side*module_x,module_y,module_z]) cube([module_width,module_depth,module_height],center=true);
}
module optical_module(side){
 translate([side*(bridge_width/2+lens_span-4),optical_y,3])
 cube([optical_width,optical_depth,optical_height],center=true);
}
color([.17,.18,.20]){
 translate([-frame_width/2,-front_depth/2,lens_height/2-2.5]) cube([frame_width,front_depth,5]);
 translate([-bridge_width/2,-front_depth/2,-bridge_height/2]) cube([bridge_width,front_depth+1,bridge_height]);
 rim(-1);rim(1);hinge(-1);hinge(1);temple(-1);temple(1);
}
optical_module(-1); optical_module(1);
if(show_compute){compute_module(-1);compute_module(1);}
if(show_lens){
 for(side=[-1,1]) translate([side*(bridge_width/2+lens_span/2-1),-optical_y,0])
  color([.3,.6,.9,.25]) cube([lens_span,lens_thickness,lens_height],center=true);
}
if(show_pupil){
 for(side=[-1,1]) translate([side*(bridge_width/2+lens_span/2-1),-28,0])
  color([.9,.25,.25,.45]) sphere(r=pupil_radius);
}
